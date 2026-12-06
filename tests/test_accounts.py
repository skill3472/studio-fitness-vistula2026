"""US-01-01 Rejestracja klienta, US-01-02 Moje dane."""

import pytest
from conftest import PASSWORD
from fastapi.testclient import TestClient
from pydantic import ValidationError

from auth.exceptions import ForbiddenError, UserAlreadyExists
from auth.models import UserRegister
from auth.schema import Role

VALID = {
    "username": "ala@example.com",
    "password": PASSWORD,
    "first_name": "Ala",
    "last_name": "Nowak",
}


# --- Service / validation -----------------------------------------------------


def test_registration_creates_client_with_normalized_email(register):
    user = register("  Ala@Example.COM ")

    assert user.username == "ala@example.com"
    assert user.role == Role.CLIENT
    assert (user.first_name, user.last_name) == ("Jan", "Kowalski")


@pytest.mark.parametrize("missing", ["username", "password", "first_name", "last_name"])
def test_missing_field_rejected(missing):
    data = {k: v for k, v in VALID.items() if k != missing}

    with pytest.raises(ValidationError) as exc:
        UserRegister(**data)

    assert exc.value.errors()[0]["loc"] == (missing,)


@pytest.mark.parametrize("field", ["first_name", "last_name"])
def test_blank_name_rejected(field):
    with pytest.raises(ValidationError):
        UserRegister(**{**VALID, field: "   "})


@pytest.mark.parametrize("email", ["not-an-email", "a@b", "a b@c.pl", "@c.pl"])
def test_invalid_email_rejected(email):
    with pytest.raises(ValidationError, match="Niepoprawny e-mail"):
        UserRegister(**{**VALID, "username": email})


@pytest.mark.parametrize("password", ["12345", "ż" * 37])  # too short / > 72 bytes
def test_invalid_password_rejected(password):
    with pytest.raises(ValidationError):
        UserRegister(**{**VALID, "password": password})


def test_duplicate_email_rejected_case_insensitively(register, client):
    with pytest.raises(UserAlreadyExists, match="Konto z tym e-mailem już istnieje"):
        register("JAN@example.com")


def test_client_sees_only_own_data(auth, register, client, admin):
    other = register("ola@example.com")

    assert auth.get_user_for(client, client.id).id == client.id
    with pytest.raises(ForbiddenError):
        auth.get_user_for(client, other.id)


def test_admin_sees_any_user(auth, register, admin):
    other = register("ola@example.com")

    assert auth.get_user_for(admin, other.id).id == other.id


# --- HTTP ---------------------------------------------------------------------


def test_register_endpoint(api: TestClient):
    response = api.post("/api/auth/register", json=VALID)

    assert response.status_code == 201
    body = response.json()
    assert body["username"] == "ala@example.com"
    assert body["role"] == "client"
    assert "password_hash" not in body


def test_register_endpoint_missing_field(api: TestClient):
    response = api.post(
        "/api/auth/register", json={"username": "ala@example.com", "password": PASSWORD}
    )

    assert response.status_code == 422
    missing = {err["loc"][-1] for err in response.json()["detail"]}
    assert missing == {"first_name", "last_name"}


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("username", "not-an-email", "Niepoprawny e-mail"),
        ("password", "12345", "Hasło musi mieć co najmniej 6 znaków"),
    ],
)
def test_register_endpoint_validation_message(api: TestClient, field, value, message):
    response = api.post("/api/auth/register", json={**VALID, field: value})

    assert response.status_code == 422
    [error] = response.json()["detail"]
    assert error["loc"] == ["body", field]
    assert error["msg"] == message  # exactly as in the story, no "Value error, "


def test_register_endpoint_duplicate(api: TestClient):
    api.post("/api/auth/register", json=VALID)

    response = api.post(
        "/api/auth/register", json={**VALID, "username": "ALA@example.com"}
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Konto z tym e-mailem już istnieje"


def test_login_is_case_insensitive(api: TestClient, client):
    response = api.post(
        "/api/auth/login", data={"username": "Jan@Example.com", "password": PASSWORD}
    )

    assert response.status_code == 200
    assert response.json()["access_token"]


def test_login_wrong_password(api: TestClient, client):
    response = api.post(
        "/api/auth/login", data={"username": client.username, "password": "wrong!"}
    )

    assert response.status_code == 401


def test_me(api: TestClient, client, client_headers):
    response = api.get("/api/auth/me", headers=client_headers)

    assert response.status_code == 200
    body = response.json()
    assert (body["first_name"], body["last_name"], body["username"]) == (
        "Jan",
        "Kowalski",
        "jan@example.com",
    )


@pytest.mark.parametrize(
    "headers", [{}, {"Authorization": "Bearer not-a-token"}], ids=["none", "invalid"]
)
def test_me_requires_login(api: TestClient, headers):
    assert api.get("/api/auth/me", headers=headers).status_code == 401


def test_user_by_id_own_and_foreign(api: TestClient, client, admin, client_headers):
    assert api.get(f"/api/auth/{client.id}", headers=client_headers).status_code == 200

    response = api.get(f"/api/auth/{admin.id}", headers=client_headers)
    assert response.status_code == 403
    assert response.json()["detail"] == "Brak uprawnień"


def test_user_by_id_as_admin(api: TestClient, client, admin_headers):
    assert api.get(f"/api/auth/{client.id}", headers=admin_headers).status_code == 200
    assert api.get("/api/auth/9999", headers=admin_headers).status_code == 404
