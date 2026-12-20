"""US-01-09 Odzyskiwanie hasła (PO decision sfv-23)."""

import re
from datetime import timedelta

import pytest
from conftest import PASSWORD
from fastapi.testclient import TestClient

from auth.exceptions import InvalidCredentials, InvalidResetCode
from auth.models import UserLogin
from config import settings

NEW_PASSWORD = "nowe-haslo"


@pytest.fixture
def clock(monkeypatch):
    """Moves the reset codes' clock forward by the given time."""
    from auth import service

    real = service.utcnow
    offset = timedelta()

    def _advance(delta: timedelta) -> None:
        nonlocal offset
        offset += delta

    monkeypatch.setattr(service, "utcnow", lambda: real() + offset)
    return _advance


def code_from(mail) -> str:
    match = re.search(r"\b(\d{6})\b", mail.body)
    assert match, mail.body
    return match.group(1)


def request_code(auth, email="jan@example.com") -> str:
    message = auth.request_password_reset(email)
    assert message is not None
    return code_from(message)


# --- Service ------------------------------------------------------------------


def test_reset_password_with_code(auth, client):
    code = request_code(auth)

    auth.verify_reset_code(client.username, code)
    auth.reset_password(client.username, code, NEW_PASSWORD)

    assert auth.login(UserLogin(username=client.username, password=NEW_PASSWORD))


def test_old_password_stops_working(auth, client):
    auth.reset_password(client.username, request_code(auth), NEW_PASSWORD)

    with pytest.raises(InvalidCredentials):
        auth.login(UserLogin(username=client.username, password=PASSWORD))


def test_mail_goes_to_the_account(auth, client):
    message = auth.request_password_reset(client.username)

    assert message.to == client.username
    assert "Jan" in message.body


def test_unknown_email_sends_nothing(auth, client):
    assert auth.request_password_reset("nikt@example.com") is None


def test_code_works_once(auth, client):
    code = request_code(auth)
    auth.reset_password(client.username, code, NEW_PASSWORD)

    with pytest.raises(InvalidResetCode):
        auth.reset_password(client.username, code, "jeszcze-inne")


def test_wrong_code(auth, client):
    code = request_code(auth)
    wrong = "000000" if code != "000000" else "111111"

    with pytest.raises(InvalidResetCode, match="Niepoprawny lub wygasły kod"):
        auth.verify_reset_code(client.username, wrong)


def test_code_for_another_account_rejected(auth, client, register):
    register("ola@example.com")
    code = request_code(auth)

    with pytest.raises(InvalidResetCode):
        auth.verify_reset_code("ola@example.com", code)


def test_code_expires(auth, client, clock):
    code = request_code(auth)
    clock(timedelta(minutes=settings.PASSWORD_RESET_CODE_MINUTES))

    with pytest.raises(InvalidResetCode):
        auth.verify_reset_code(client.username, code)


def test_too_many_wrong_attempts_kill_the_code(auth, client):
    code = request_code(auth)
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(settings.PASSWORD_RESET_MAX_ATTEMPTS):
        with pytest.raises(InvalidResetCode):
            auth.verify_reset_code(client.username, wrong)

    with pytest.raises(InvalidResetCode):
        auth.verify_reset_code(client.username, code)


def test_second_request_within_a_minute_sends_nothing(auth, client):
    request_code(auth)

    assert auth.request_password_reset(client.username) is None


def test_new_code_replaces_old_one(auth, client, clock):
    old = request_code(auth)
    clock(timedelta(minutes=2))
    new = request_code(auth)

    if old != new:
        with pytest.raises(InvalidResetCode):
            auth.verify_reset_code(client.username, old)
    auth.verify_reset_code(client.username, new)


# --- HTTP ---------------------------------------------------------------------


def test_reset_flow_over_http(api: TestClient, client, outbox):
    response = api.post("/api/auth/password-reset", json={"email": " Jan@Example.com "})
    assert response.status_code == 202
    assert [m.to for m in outbox] == [client.username]
    code = code_from(outbox[0])

    body = {"email": client.username, "code": code}
    assert api.post("/api/auth/password-reset/verify", json=body).status_code == 204
    response = api.post(
        "/api/auth/password-reset/confirm", json=body | {"password": NEW_PASSWORD}
    )
    assert response.status_code == 204

    login = api.post(
        "/api/auth/login",
        data={"username": client.username, "password": NEW_PASSWORD},
    )
    assert login.status_code == 200


def test_unknown_email_gets_same_answer(api: TestClient, outbox):
    response = api.post("/api/auth/password-reset", json={"email": "nikt@example.com"})

    assert response.status_code == 202
    assert outbox == []


def test_wrong_code_over_http(api: TestClient, client):
    response = api.post(
        "/api/auth/password-reset/verify",
        json={"email": client.username, "code": "123456"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Niepoprawny lub wygasły kod"


def test_new_password_is_validated(api: TestClient, client, outbox):
    api.post("/api/auth/password-reset", json={"email": client.username})

    response = api.post(
        "/api/auth/password-reset/confirm",
        json={"email": client.username, "code": code_from(outbox[0]), "password": "x"},
    )

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "password"]
