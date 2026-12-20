"""HTTP tests for the schedule and reservation endpoints (US-02-01 to US-02-07)."""

from datetime import timedelta

import pytest
from conftest import NOW, TOMORROW_18, bearer
from fastapi.testclient import TestClient

from auth.schema import Role

ADMIN_ENDPOINTS = [
    ("POST", "/api/schedule/sessions"),
    ("PATCH", "/api/schedule/sessions/{id}"),
    ("DELETE", "/api/schedule/sessions/{id}"),
    ("POST", "/api/schedule/sessions/{id}/cancel"),
]


@pytest.fixture
def session(add_session):
    return add_session()


@pytest.fixture
def session_body(class_types, rooms, trainer) -> dict:
    return {
        "class_type_id": class_types["Joga"].id,
        "trainer_id": trainer.id,
        "room_id": rooms["Sala 1"].id,
        "date": "2026-12-07",
        "start_time": "18:00",
        "end_time": "19:00",
        "capacity": 12,
    }


def book(api: TestClient, session_id: int, headers: dict):
    return api.post(
        f"/api/schedule/sessions/{session_id}/reservations", headers=headers
    )


# --- Access control -----------------------------------------------------------


@pytest.mark.parametrize(("method", "path"), ADMIN_ENDPOINTS)
@pytest.mark.parametrize("who", ["client_headers", "trainer_headers"])
def test_admin_endpoints_reject_others(
    api: TestClient, session, session_body, request, method, path, who
):
    """US-02-05 #16."""
    response = api.request(
        method,
        path.format(id=session.id),
        headers=request.getfixturevalue(who),
        json=session_body,
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Brak uprawnień"


@pytest.mark.parametrize(
    ("method", "path"),
    [
        *ADMIN_ENDPOINTS,
        ("POST", "/api/schedule/sessions/{id}/reservations"),
        ("GET", "/api/schedule/sessions/{id}/participants"),
        ("GET", "/api/reservations/me"),
        ("POST", "/api/reservations/1/cancel"),
    ],
)
def test_endpoints_require_login(api: TestClient, session, method, path):
    """US-02-02 #3: the frontend sends the guest to the login page on 401."""
    assert api.request(method, path.format(id=session.id)).status_code == 401


# --- US-02-01 Przeglądanie grafiku --------------------------------------------


def test_dictionaries_are_public(api: TestClient, trainer, schedule):
    types = api.get("/api/schedule/class-types").json()
    trainers = api.get("/api/schedule/trainers").json()
    rooms = api.get("/api/schedule/rooms").json()

    assert "Joga" in [t["name"] for t in types]
    assert trainers == [
        {"id": trainer.id, "first_name": "Anna", "last_name": "Kowalski"}
    ]
    assert "Sala 1" in [r["name"] for r in rooms]


def test_schedule_for_guest(api: TestClient, session):
    response = api.get("/api/schedule/sessions")

    assert response.status_code == 200
    [entry] = response.json()
    assert entry["id"] == session.id
    assert entry["starts_at"] == "2026-12-07T18:00:00+01:00"
    assert (entry["free"], entry["capacity"], entry["cancelled"]) == (12, 12, False)
    assert entry["booked_by_me"] is None


def test_schedule_with_invalid_token_is_shown_as_to_guest(api: TestClient, session):
    response = api.get(
        "/api/schedule/sessions", headers={"Authorization": "Bearer nonsense"}
    )

    assert response.status_code == 200
    assert response.json()[0]["booked_by_me"] is None


def test_schedule_marks_my_booking(api: TestClient, session, assign, client_headers):
    assign("8 wejść")
    book(api, session.id, client_headers)

    [entry] = api.get("/api/schedule/sessions", headers=client_headers).json()

    assert entry["booked_by_me"] is True
    assert entry["free"] == 11


def test_schedule_filters(api: TestClient, add_session, class_types):
    add_session()
    crossfit = add_session(
        start=TOMORROW_18 + timedelta(hours=2), class_type="Crossfit"
    )

    response = api.get(
        "/api/schedule/sessions",
        params={"class_type_id": class_types["Crossfit"].id},
    )

    assert [s["id"] for s in response.json()] == [crossfit.id]


def test_get_unknown_session(api: TestClient, schedule):
    response = api.get("/api/schedule/sessions/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Nie znaleziono zajęć"


# --- US-02-02 Zapis na zajęcia ------------------------------------------------


def test_book(api: TestClient, session, assign, client_headers):
    assign("8 wejść")

    response = book(api, session.id, client_headers)

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "active"
    assert body["session"]["booked"] == 1
    assert body["cancellable"] is True
    assert body["warning"] is None
    assert api.get("/api/passes/me", headers=client_headers).json()["entries_left"] == 7


def test_late_booking_returns_warning(
    api: TestClient, add_session, assign, client_headers
):
    session = add_session(start=NOW + timedelta(hours=3))
    assign("8 wejść")

    body = book(api, session.id, client_headers).json()

    assert body["cancellable"] is False
    assert "nie da się już anulować" in body["warning"]


def test_booking_without_pass(api: TestClient, session, client_headers):
    response = book(api, session.id, client_headers)

    assert response.status_code == 409
    assert response.json()["detail"] == "Nie masz aktywnego karnetu"


def test_booking_full_class(
    api: TestClient, add_session, assign, register, client_headers
):
    session = add_session(capacity=1)
    other = register("ola@example.com")
    assign("8 wejść", user_id=other.id)
    assign("8 wejść")
    assert book(api, session.id, bearer(other)).status_code == 201

    response = book(api, session.id, client_headers)

    assert response.status_code == 409
    assert response.json()["detail"] == "Brak wolnych miejsc"


def test_admin_cannot_book(api: TestClient, session, admin_headers):
    assert book(api, session.id, admin_headers).status_code == 403


# --- US-02-03, US-02-04 Moje rezerwacje i anulowanie --------------------------


def test_my_reservations_and_cancel(api: TestClient, session, assign, client_headers):
    assign("8 wejść")
    reservation_id = book(api, session.id, client_headers).json()["id"]

    response = api.post(
        f"/api/reservations/{reservation_id}/cancel", headers=client_headers
    )
    mine = api.get("/api/reservations/me", headers=client_headers).json()

    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"
    assert [(r["id"], r["status"], r["cancellable"]) for r in mine] == [
        (reservation_id, "cancelled", False)
    ]
    assert api.get("/api/passes/me", headers=client_headers).json()["entries_left"] == 8


def test_cancel_too_late(api: TestClient, add_session, assign, client_headers):
    session = add_session(start=NOW + timedelta(hours=3))
    assign("8 wejść")
    reservation_id = book(api, session.id, client_headers).json()["id"]

    response = api.post(
        f"/api/reservations/{reservation_id}/cancel", headers=client_headers
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Za późno na anulowanie"


def test_admin_cancels_for_client(
    api: TestClient, add_session, assign, client_headers, admin_headers
):
    session = add_session(start=NOW + timedelta(hours=3))
    assign("8 wejść")
    reservation_id = book(api, session.id, client_headers).json()["id"]

    response = api.post(
        f"/api/reservations/{reservation_id}/cancel", headers=admin_headers
    )

    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"


def test_cannot_cancel_someone_elses(
    api: TestClient, session, assign, client_headers, register
):
    assign("8 wejść")
    reservation_id = book(api, session.id, client_headers).json()["id"]
    other = bearer(register("ola@example.com"))

    response = api.post(f"/api/reservations/{reservation_id}/cancel", headers=other)

    assert response.status_code == 403
    assert api.get("/api/reservations/me", headers=other).json() == []


# --- US-02-05 Zarządzanie grafikiem -------------------------------------------


def test_create_session(api: TestClient, session_body, admin_headers):
    response = api.post(
        "/api/schedule/sessions", json=session_body, headers=admin_headers
    )

    assert response.status_code == 201
    assert response.json()["starts_at"] == "2026-12-07T18:00:00+01:00"
    assert [s["id"] for s in api.get("/api/schedule/sessions").json()] == [
        response.json()["id"]
    ]


def test_create_session_missing_field(api: TestClient, session_body, admin_headers):
    del session_body["room_id"]

    response = api.post(
        "/api/schedule/sessions", json=session_body, headers=admin_headers
    )

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "room_id"]


def test_create_session_zero_capacity(api: TestClient, session_body, admin_headers):
    response = api.post(
        "/api/schedule/sessions",
        json=session_body | {"capacity": 0},
        headers=admin_headers,
    )

    assert response.status_code == 422
    assert (
        response.json()["detail"][0]["msg"] == "Limit miejsc musi wynosić co najmniej 1"
    )


def test_create_session_in_past(api: TestClient, session_body, admin_headers):
    response = api.post(
        "/api/schedule/sessions",
        json=session_body | {"date": "2026-12-05"},
        headers=admin_headers,
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "Nie można dodać zajęć w przeszłości"


def test_update_session(api: TestClient, session, admin_headers):
    response = api.patch(
        f"/api/schedule/sessions/{session.id}",
        json={"capacity": 20, "start_time": "17:30"},
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json()["capacity"] == 20
    assert response.json()["starts_at"] == "2026-12-07T17:30:00+01:00"


def test_update_time_with_bookings(
    api: TestClient, session, assign, client_headers, admin_headers
):
    assign("8 wejść")
    book(api, session.id, client_headers)

    response = api.patch(
        f"/api/schedule/sessions/{session.id}",
        json={"start_time": "17:30"},
        headers=admin_headers,
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Odwołaj zajęcia i dodaj nowy termin"


def test_delete_session(api: TestClient, session, admin_headers):
    response = api.delete(f"/api/schedule/sessions/{session.id}", headers=admin_headers)

    assert response.status_code == 204
    assert api.get(f"/api/schedule/sessions/{session.id}").status_code == 404


# --- US-02-06 Odwołanie zajęć -------------------------------------------------


def test_cancel_session(
    api: TestClient, session, assign, client_headers, admin_headers
):
    assign("8 wejść")
    book(api, session.id, client_headers)

    response = api.post(
        f"/api/schedule/sessions/{session.id}/cancel", headers=admin_headers
    )
    again = api.post(
        f"/api/schedule/sessions/{session.id}/cancel", headers=admin_headers
    )
    [mine] = api.get("/api/reservations/me", headers=client_headers).json()

    assert response.status_code == 200
    assert response.json()["cancelled"] is True
    assert again.status_code == 409
    assert (mine["status"], mine["session"]["cancelled"]) == ("class_cancelled", True)
    assert book(api, session.id, client_headers).json()["detail"] == (
        "Zajęcia zostały odwołane"
    )


# --- US-02-07 Lista uczestników -----------------------------------------------


def test_participants(
    api: TestClient, session, assign, client, client_headers, trainer_headers
):
    assign("8 wejść")
    reservation_id = book(api, session.id, client_headers).json()["id"]

    response = api.get(
        f"/api/schedule/sessions/{session.id}/participants", headers=trainer_headers
    )

    assert response.status_code == 200
    body = response.json()
    assert body["participants"] == [
        {
            "reservation_id": reservation_id,
            "user_id": client.id,
            "first_name": "Jan",
            "last_name": "Kowalski",
        }
    ]
    assert (body["session"]["booked"], body["session"]["capacity"]) == (1, 12)


@pytest.mark.parametrize("role", [Role.CLIENT, Role.TRAINER])
def test_participants_forbidden(api: TestClient, session, register, role):
    """US-02-07 #4 (another trainer's class) and #6 (a client)."""
    user = register("piotr@example.com", role=role)

    response = api.get(
        f"/api/schedule/sessions/{session.id}/participants", headers=bearer(user)
    )

    assert response.status_code == 403


# --- PO decision sfv-15: admin cancels less than 12 h before --------------------


@pytest.mark.parametrize(
    ("body", "returned", "left"),
    [
        (None, False, 7),
        ({"refund_exception": False}, False, 7),
        ({"refund_exception": True}, True, 8),
    ],
    ids=["no-body", "no-exception", "exception"],
)
def test_admin_late_cancel_refunds_only_with_exception(
    api: TestClient,
    add_session,
    assign,
    client_headers,
    admin_headers,
    body,
    returned,
    left,
):
    session = add_session(start=NOW + timedelta(hours=3))
    assign("8 wejść")
    reservation_id = book(api, session.id, client_headers).json()["id"]

    response = api.post(
        f"/api/reservations/{reservation_id}/cancel", headers=admin_headers, json=body
    )
    my_pass = api.get("/api/passes/me", headers=client_headers).json()

    assert response.status_code == 200
    assert response.json()["entry_returned"] is returned
    assert my_pass["entries_left"] == left


def test_client_cannot_use_refund_exception(
    api: TestClient, add_session, assign, client_headers
):
    session = add_session(start=NOW + timedelta(hours=3))
    assign("8 wejść")
    reservation_id = book(api, session.id, client_headers).json()["id"]

    response = api.post(
        f"/api/reservations/{reservation_id}/cancel",
        headers=client_headers,
        json={"refund_exception": True},
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Za późno na anulowanie"


# --- PO decision sfv-16: e-mail only when a class is cancelled ------------------


def test_cancelling_class_emails_booked_clients(
    api: TestClient,
    session,
    assign,
    register,
    client,
    client_headers,
    admin_headers,
    outbox,
):
    other = register("ola@example.com", first_name="Ola")
    assign("8 wejść")
    assign("8 wejść", user_id=other.id)
    book(api, session.id, client_headers)
    reservation_id = book(api, session.id, bearer(other)).json()["id"]
    api.post(f"/api/reservations/{reservation_id}/cancel", headers=bearer(other))
    assert outbox == []  # booking and cancelling a reservation send nothing

    api.post(f"/api/schedule/sessions/{session.id}/cancel", headers=admin_headers)

    [message] = outbox
    assert message.to == client.username
    assert message.subject == "Zajęcia odwołane: Joga, 7 grudnia o 18:00"
    assert "Jan" in message.body


def test_cancelling_empty_class_sends_nothing(
    api: TestClient, session, admin_headers, outbox
):
    api.post(f"/api/schedule/sessions/{session.id}/cancel", headers=admin_headers)

    assert outbox == []


def test_mail_failure_does_not_undo_cancellation(
    api: TestClient, session, assign, client_headers, admin_headers, monkeypatch
):
    from common import mail

    def broken(_):
        raise OSError("Resend down")

    monkeypatch.setattr(mail, "_deliver", broken)
    assign("8 wejść")
    book(api, session.id, client_headers)

    response = api.post(
        f"/api/schedule/sessions/{session.id}/cancel", headers=admin_headers
    )

    assert response.status_code == 200
    assert api.get(f"/api/schedule/sessions/{session.id}").json()["cancelled"]


# --- PO decision sfv-19: personal training --------------------------------------


@pytest.fixture
def personal(add_session, client):
    return add_session(capacity=1, client_id=client.id, class_type="Trening personalny")


@pytest.mark.parametrize(
    ("who", "visible"),
    [
        (None, False),
        ("other_headers", False),
        ("client_headers", True),
        ("trainer_headers", True),
        ("admin_headers", True),
    ],
)
def test_personal_training_visible_only_to_its_client(
    api: TestClient, personal, register, request, who, visible
):
    if who == "other_headers":
        headers = bearer(register("ola@example.com"))
    elif who is None:
        headers = {}
    else:
        headers = request.getfixturevalue(who)

    listed = api.get("/api/schedule/sessions", headers=headers).json()
    single = api.get(f"/api/schedule/sessions/{personal.id}", headers=headers)

    assert ([s["id"] for s in listed] == [personal.id]) is visible
    assert single.status_code == (200 if visible else 404)


def test_personal_training_shows_its_client(
    api: TestClient, personal, client, client_headers
):
    [listed] = api.get("/api/schedule/sessions", headers=client_headers).json()

    assert listed["client"] == {
        "id": client.id,
        "first_name": "Jan",
        "last_name": "Kowalski",
    }


def test_only_assigned_client_books_personal_training(
    api: TestClient, personal, register, assign, client_headers
):
    other = register("ola@example.com")
    assign("8 wejść", user_id=other.id)
    assign("8 wejść")

    refused = book(api, personal.id, bearer(other))
    booked = book(api, personal.id, client_headers)

    assert (refused.status_code, refused.json()["detail"]) == (
        404,
        "Nie znaleziono zajęć",
    )
    assert booked.status_code == 201


def test_create_personal_training(api: TestClient, session_body, client, admin_headers):
    response = api.post(
        "/api/schedule/sessions",
        headers=admin_headers,
        json=session_body | {"capacity": 1, "client_id": client.id},
    )

    assert response.status_code == 201
    assert response.json()["client"]["id"] == client.id


@pytest.mark.parametrize(
    ("change", "status", "detail"),
    [
        ({"capacity": 2}, 422, "Trening personalny ma 1 miejsce"),
        ({"capacity": 1, "client_id": 9999}, 404, "Nie znaleziono klienta"),
    ],
)
def test_create_personal_training_rejections(
    api: TestClient, session_body, client, admin_headers, change, status, detail
):
    body = session_body | {"client_id": client.id} | change

    response = api.post("/api/schedule/sessions", headers=admin_headers, json=body)

    assert (response.status_code, response.json()["detail"]) == (status, detail)


def test_trainer_cannot_be_personal_client(
    api: TestClient, session_body, trainer, admin_headers
):
    response = api.post(
        "/api/schedule/sessions",
        headers=admin_headers,
        json=session_body | {"capacity": 1, "client_id": trainer.id},
    )

    assert response.status_code == 404


def test_open_class_becomes_personal_and_back(
    api: TestClient, session, client, admin_headers
):
    url = f"/api/schedule/sessions/{session.id}"

    made = api.patch(
        url, headers=admin_headers, json={"capacity": 1, "client_id": client.id}
    )
    kept = api.patch(url, headers=admin_headers, json={"room_id": session.room_id})
    opened = api.patch(
        url, headers=admin_headers, json={"client_id": None, "capacity": 5}
    )

    assert made.json()["client"]["id"] == client.id
    assert kept.json()["client"]["id"] == client.id
    assert (opened.json()["client"], opened.json()["capacity"]) == (None, 5)


def test_booked_personal_training_keeps_its_client(
    api: TestClient, personal, register, assign, client_headers, admin_headers
):
    other = register("ola@example.com")
    assign("8 wejść")
    book(api, personal.id, client_headers)

    response = api.patch(
        f"/api/schedule/sessions/{personal.id}",
        headers=admin_headers,
        json={"client_id": other.id},
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Odwołaj zajęcia i dodaj nowy termin"


def test_cancelled_personal_training_emails_unbooked_client(
    api: TestClient, personal, client, admin_headers, outbox
):
    api.post(f"/api/schedule/sessions/{personal.id}/cancel", headers=admin_headers)

    [message] = outbox
    assert message.to == client.username
    assert message.subject.startswith("Zajęcia odwołane: Trening personalny")
