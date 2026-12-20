"""
Granting and taking back the trainer role from the admin panel: US-02-08,
PO decision SFV-62.
"""

from datetime import timedelta

import pytest
from conftest import NOW, TOMORROW_18, bearer
from fastapi.testclient import TestClient

from auth.models import User as UserSchema
from auth.schema import Role, User
from schedule.exceptions import (
    AlreadyTrainer,
    ClientHasUpcomingClasses,
    NotAClient,
    TrainerHasUpcomingClasses,
    TrainerNotFound,
    UserNotFound,
)
from schedule.models import SessionCreate


def role_of(db, user_id: int) -> Role:
    db.expire_all()
    user = db.get(User, user_id)
    assert user is not None
    return user.role


# --- Granting -------------------------------------------------------------------


def test_grant_makes_client_a_trainer(schedule, db, client):
    """#1"""
    trainer = schedule.grant_trainer(client.id)

    assert trainer.role == Role.TRAINER
    assert role_of(db, client.id) == Role.TRAINER
    assert client.id in [t.id for t in schedule.list_trainers()]


def test_new_trainer_can_be_given_classes(schedule, client, class_types, rooms):
    """#2"""
    schedule.grant_trainer(client.id)

    session = schedule.create_session(
        SessionCreate(
            class_type_id=class_types["Joga"].id,
            trainer_id=client.id,
            room_id=rooms["Sala 1"].id,
            date=TOMORROW_18.date(),
            start_time=TOMORROW_18.time(),
            end_time=(TOMORROW_18 + timedelta(hours=1)).time(),
            capacity=12,
        )
    )

    assert session.trainer_id == client.id


def test_grant_unknown_user(schedule):
    with pytest.raises(UserNotFound):
        schedule.grant_trainer(999)


def test_grant_twice(schedule, trainer):
    with pytest.raises(AlreadyTrainer):
        schedule.grant_trainer(trainer.id)


def test_admin_is_not_made_a_trainer(schedule, db, admin):
    """#7, sfv-4: one role at a time."""
    with pytest.raises(NotAClient):
        schedule.grant_trainer(admin.id)
    assert role_of(db, admin.id) == Role.ADMIN


def test_grant_refused_while_client_has_upcoming_booking(
    schedule, db, client, add_session, assign
):
    """#8: a trainer could not use the booking (sfv-4)."""
    assign("8 wejść")
    schedule.book(client, add_session().id)

    with pytest.raises(ClientHasUpcomingClasses):
        schedule.grant_trainer(client.id)
    assert role_of(db, client.id) == Role.CLIENT


def test_grant_refused_while_client_has_personal_training(
    schedule, client, add_session
):
    """#8: also before the client booked it."""
    add_session(capacity=1, client_id=client.id)

    with pytest.raises(ClientHasUpcomingClasses):
        schedule.grant_trainer(client.id)


def test_grant_allowed_after_bookings_are_over(
    schedule, client, add_session, assign, at
):
    assign("8 wejść")
    schedule.book(client, add_session().id)
    at(TOMORROW_18 + timedelta(hours=1))

    assert schedule.grant_trainer(client.id).role == Role.TRAINER


def test_grant_allowed_after_booking_cancelled(schedule, client, add_session, assign):
    assign("8 wejść")
    reservation, _ = schedule.book(client, add_session().id)
    schedule.cancel_reservation(client, reservation.id)

    assert schedule.grant_trainer(client.id).role == Role.TRAINER


# --- Taking back ----------------------------------------------------------------


def test_revoke_makes_trainer_a_client(schedule, db, trainer):
    """#3"""
    schedule.revoke_trainer(trainer.id)

    assert role_of(db, trainer.id) == Role.CLIENT
    assert schedule.list_trainers() == []


def test_revoke_refused_while_trainer_has_upcoming_class(
    schedule, db, trainer, add_session
):
    """#4, SFV-62 #2"""
    add_session()

    with pytest.raises(TrainerHasUpcomingClasses):
        schedule.revoke_trainer(trainer.id)
    assert role_of(db, trainer.id) == Role.TRAINER


def test_revoke_refused_during_class(schedule, trainer, add_session, at):
    """A class that has started but not ended still counts."""
    add_session()
    at(TOMORROW_18 + timedelta(minutes=30))

    with pytest.raises(TrainerHasUpcomingClasses):
        schedule.revoke_trainer(trainer.id)


def test_revoke_allowed_when_only_cancelled_classes_left(
    schedule, db, trainer, add_session
):
    schedule.cancel_session(add_session().id)

    schedule.revoke_trainer(trainer.id)

    assert role_of(db, trainer.id) == Role.CLIENT


def test_class_history_stays_with_trainer(schedule, db, trainer, add_session):
    """#5, SFV-62 #3"""
    past = add_session(start=NOW - timedelta(days=1))

    schedule.revoke_trainer(trainer.id)

    db.expire_all()
    session = schedule.get_session(past.id)
    assert session.trainer_id == trainer.id
    assert session.trainer.first_name == "Anna"


def test_former_trainer_can_book(schedule, trainer, add_session, assign, register):
    """#6: the account is an ordinary client again."""
    other = register("piotr@example.com", role=Role.TRAINER, first_name="Piotr")
    schedule.revoke_trainer(trainer.id)
    assign("8 wejść", user_id=trainer.id)
    former = UserSchema.model_validate(schedule.db.get(User, trainer.id))

    reservation, _ = schedule.book(former, add_session(trainer_id=other.id).id)

    assert reservation.user_id == trainer.id


@pytest.mark.parametrize("who", ["client", "admin"])
def test_revoke_from_non_trainer(schedule, request, who):
    user = request.getfixturevalue(who)
    with pytest.raises(TrainerNotFound):
        schedule.revoke_trainer(user.id)


def test_revoke_unknown_user(schedule):
    with pytest.raises(TrainerNotFound):
        schedule.revoke_trainer(999)


# --- HTTP -----------------------------------------------------------------------


def test_api_grant(api: TestClient, client, admin_headers):
    response = api.post(
        "/api/schedule/trainers", json={"user_id": client.id}, headers=admin_headers
    )

    assert response.status_code == 201
    assert response.json() == {
        "id": client.id,
        "first_name": "Jan",
        "last_name": "Kowalski",
    }
    me = api.get("/api/auth/me", headers=bearer(client)).json()
    assert me["role"] == "trainer"


def test_api_revoke(api: TestClient, trainer, admin_headers):
    response = api.delete(f"/api/schedule/trainers/{trainer.id}", headers=admin_headers)

    assert response.status_code == 204
    assert api.get("/api/schedule/trainers").json() == []


@pytest.mark.parametrize(
    ("method", "path", "status", "detail"),
    [
        ("POST", "/api/schedule/trainers", 404, "Nie znaleziono użytkownika"),
        ("DELETE", "/api/schedule/trainers/999", 404, "Nie znaleziono trenera"),
    ],
)
def test_api_unknown_user(api: TestClient, admin_headers, method, path, status, detail):
    response = api.request(method, path, json={"user_id": 999}, headers=admin_headers)

    assert response.status_code == status
    assert response.json()["detail"] == detail


def test_api_errors(api: TestClient, trainer, admin, add_session, admin_headers):
    add_session()

    assert api.post(
        "/api/schedule/trainers", json={"user_id": trainer.id}, headers=admin_headers
    ).json() == {"detail": "Użytkownik jest już trenerem"}
    assert api.post(
        "/api/schedule/trainers", json={"user_id": admin.id}, headers=admin_headers
    ).json() == {"detail": "Uprawnienia trenera można nadać tylko klientowi"}
    response = api.delete(f"/api/schedule/trainers/{trainer.id}", headers=admin_headers)
    assert response.status_code == 409
    assert response.json()["detail"] == "Trener ma zaplanowane zajęcia"


def test_api_grant_with_booking(
    api: TestClient, client, add_session, assign, schedule, admin_headers
):
    assign("8 wejść")
    schedule.book(client, add_session().id)

    response = api.post(
        "/api/schedule/trainers", json={"user_id": client.id}, headers=admin_headers
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Klient ma zaplanowane zajęcia"


@pytest.mark.parametrize("who", ["client", "trainer"])
@pytest.mark.parametrize(
    ("method", "path"),
    [("POST", "/api/schedule/trainers"), ("DELETE", "/api/schedule/trainers/{id}")],
)
def test_api_admin_only(api: TestClient, request, client, trainer, who, method, path):
    """#9"""
    user = request.getfixturevalue(who)
    response = api.request(
        method,
        path.format(id=trainer.id),
        json={"user_id": client.id},
        headers=bearer(user),
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Brak uprawnień"
