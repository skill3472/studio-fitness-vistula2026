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
