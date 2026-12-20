"""HTTP tests for the passes and clients endpoints (US-01-03 to US-01-06)."""

import pytest
from conftest import TODAY, bearer
from fastapi.testclient import TestClient

ADMIN_ENDPOINTS = [
    ("GET", "/api/clients"),
    ("GET", "/api/clients/{id}"),
    ("GET", "/api/clients/{id}/passes"),
    ("POST", "/api/clients/{id}/passes"),
]


def assign_body(pass_type_id: int, **extra) -> dict:
    return {"pass_type_id": pass_type_id, "start_date": TODAY.isoformat(), **extra}


# --- Access control -----------------------------------------------------------


@pytest.mark.parametrize(("method", "path"), ADMIN_ENDPOINTS)
def test_admin_endpoints_reject_clients(
    api: TestClient, client, client_headers, types, method, path
):
    response = api.request(
        method,
        path.format(id=client.id),
        headers=client_headers,
        json=assign_body(types["8 wejść"].id),
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Brak uprawnień"


@pytest.mark.parametrize(("method", "path"), ADMIN_ENDPOINTS)
def test_admin_endpoints_require_login(api: TestClient, client, method, path):
    assert api.request(method, path.format(id=client.id)).status_code == 401


@pytest.mark.parametrize(
    "path", ["/api/passes/me", "/api/passes/me/check?on=2026-12-06"]
)
def test_my_pass_endpoints_require_login(api: TestClient, path):
    assert api.get(path).status_code == 401


# --- US-01-03 Rodzaje karnetów ------------------------------------------------


def test_pass_types_public(api: TestClient, db, types):
    types["Kwartalny"].is_active = False
    db.commit()

    response = api.get("/api/passes/types")

    assert response.status_code == 200
    by_name = {t["name"]: t for t in response.json()}
    assert "Kwartalny" not in by_name
    assert by_name["8 wejść"]["kind"] == "quantity"
    assert by_name["8 wejść"]["entries"] == 8
    assert by_name["Miesięczny"]["unlimited"] is True
    assert by_name["Miesięczny"]["duration_days"] == 30


# --- Admin: clients -----------------------------------------------------------


def test_list_clients_excludes_admins(api: TestClient, client, admin, admin_headers):
    response = api.get("/api/clients", headers=admin_headers)

    assert response.status_code == 200
    assert [c["id"] for c in response.json()] == [client.id]


def test_get_client(api: TestClient, client, admin, admin_headers):
    assert (
        api.get(f"/api/clients/{client.id}", headers=admin_headers).status_code == 200
    )

    response = api.get(f"/api/clients/{admin.id}", headers=admin_headers)
    assert response.status_code == 404
    assert response.json()["detail"] == "Nie znaleziono klienta"


def test_client_pass_history(
    api: TestClient, assign, assign_expired, client, admin_headers
):
    assign_expired("Miesięczny")
    assign("8 wejść")

    response = api.get(f"/api/clients/{client.id}/passes", headers=admin_headers)

    assert response.status_code == 200
    assert [p["pass_type"]["name"] for p in response.json()] == [
        "8 wejść",
        "Miesięczny",
    ]
    assert [p["status"] for p in response.json()] == ["active", "expired"]


# --- US-01-04 Przypisywanie karnetu -------------------------------------------


def test_assign_quantity_pass(api: TestClient, client, types, admin_headers):
    response = api.post(
        f"/api/clients/{client.id}/passes",
        headers=admin_headers,
        json=assign_body(types["8 wejść"].id),
    )

    assert response.status_code == 201
    body = response.json()
    assert (body["entries_left"], body["entries_total"]) == (8, 8)
    assert (body["start_date"], body["end_date"]) == ("2026-12-06", "2027-01-04")
    assert body["status"] == "active"


def test_assign_time_pass(api: TestClient, client, types, admin_headers):
    response = api.post(
        f"/api/clients/{client.id}/passes",
        headers=admin_headers,
        json=assign_body(types["Miesięczny"].id, end_date="2026-12-31"),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["unlimited"] is True
    assert body["entries_left"] is None
    assert body["end_date"] == "2026-12-31"


@pytest.mark.parametrize(
    ("case", "status", "detail"),
    [
        ("active_exists", 409, "Klient ma już karnet w tym okresie"),
        ("bad_period", 422, "Niepoprawny okres ważności"),
        ("already_expired", 422, "Niepoprawny okres ważności"),
        ("unknown_client", 404, "Nie znaleziono klienta"),
        ("unknown_type", 404, "Nie znaleziono rodzaju karnetu"),
    ],
)
def test_assign_rejections(
    api: TestClient, assign, client, types, admin_headers, case, status, detail
):
    user_id = client.id
    body = assign_body(types["Miesięczny"].id)
    if case == "active_exists":
        assign("8 wejść")
    elif case == "bad_period":
        body["end_date"] = "2026-12-01"
    elif case == "already_expired":
        body.update(start_date="2026-10-01", end_date="2026-10-31")
    elif case == "unknown_client":
        user_id = 9999
    elif case == "unknown_type":
        body["pass_type_id"] = 9999

    response = api.post(
        f"/api/clients/{user_id}/passes", headers=admin_headers, json=body
    )

    assert response.status_code == status
    assert response.json()["detail"] == detail


# --- US-01-05 Mój karnet ------------------------------------------------------


def test_my_pass_none(api: TestClient, client_headers):
    response = api.get("/api/passes/me", headers=client_headers)

    assert response.status_code == 200
    assert response.json() is None


def test_my_pass(api: TestClient, passes, assign, client, client_headers):
    assign("8 wejść")
    passes.consume_entry(client.id, TODAY, reservation_id=1)
    passes.db.commit()

    response = api.get("/api/passes/me", headers=client_headers)

    assert response.status_code == 200
    body = response.json()
    assert body["pass_type"]["name"] == "8 wejść"
    assert (body["entries_left"], body["entries_total"]) == (7, 8)
    assert body["user_id"] == client.id


def test_my_pass_is_only_mine(api: TestClient, assign, register):
    other = register("ola@example.com")
    assign("8 wejść", user_id=other.id)

    response = api.get("/api/passes/me", headers=bearer(register("ewa@example.com")))

    assert response.json() is None


# --- US-01-06 Sprawdzanie karnetu ---------------------------------------------


@pytest.mark.parametrize(
    ("on", "allowed", "reason"),
    [
        ("2026-12-20", True, None),
        ("2027-03-01", False, "Karnet nie obejmuje tej daty"),
    ],
)
def test_check_my_pass(api: TestClient, assign, client_headers, on, allowed, reason):
    assign("8 wejść")

    response = api.get(f"/api/passes/me/check?on={on}", headers=client_headers)

    assert response.status_code == 200
    body = response.json()
    assert (body["allowed"], body["reason"]) == (allowed, reason)
    assert (body["pass"] is not None) == allowed


def test_check_without_pass(api: TestClient, client_headers):
    response = api.get("/api/passes/me/check?on=2026-12-20", headers=client_headers)

    assert response.json() == {
        "allowed": False,
        "reason": "Nie masz aktywnego karnetu",
        "pass": None,
    }


# --- PO decisions sfv-7, sfv-10, US-01-08 ---------------------------------------


def test_assign_in_advance_and_list_my_passes(
    api: TestClient, client, admin_headers, client_headers, types
):
    url = f"/api/clients/{client.id}/passes"
    api.post(url, headers=admin_headers, json=assign_body(types["8 wejść"].id))
    response = api.post(
        url,
        headers=admin_headers,
        json=assign_body(types["8 wejść"].id, start_date="2027-01-05"),
    )
    mine = api.get("/api/passes/me/all", headers=client_headers).json()

    assert response.status_code == 201
    assert [p["status"] for p in mine] == ["upcoming", "active"]


def test_extra_entry_price_is_public(api: TestClient, monkeypatch):
    from decimal import Decimal

    from config import settings

    assert api.get("/api/passes/extra-entry-price").json() == {"price": None}
    monkeypatch.setattr(settings, "EXTRA_ENTRY_PRICE", Decimal("25.00"))
    assert api.get("/api/passes/extra-entry-price").json() == {"price": "25.00"}


def test_top_up_over_http(api: TestClient, client, admin_headers, assign, use_up):
    cp = assign("4 wejścia")
    url = f"/api/clients/{client.id}/passes/{cp.id}/top-ups"

    refused = api.post(url, headers=admin_headers, json={"entries": 2})
    use_up(4)
    added = api.post(url, headers=admin_headers, json={"entries": 2})
    history = api.get(url, headers=admin_headers).json()
    [view] = api.get(f"/api/clients/{client.id}/passes", headers=admin_headers).json()

    assert refused.status_code == 409
    assert refused.json()["detail"] == "Karnet ma jeszcze wolne wejścia"
    assert added.status_code == 201
    assert [t["entries"] for t in history] == [2]
    assert (view["entries_left"], view["entries_total"]) == (2, 6)


@pytest.mark.parametrize("entries", [0, 101])
def test_top_up_entries_validated(
    api: TestClient, client, admin_headers, assign, entries
):
    cp = assign("4 wejścia")

    response = api.post(
        f"/api/clients/{client.id}/passes/{cp.id}/top-ups",
        headers=admin_headers,
        json={"entries": entries},
    )

    assert response.status_code == 422


def test_top_up_admin_only(api: TestClient, client, client_headers, assign):
    cp = assign("4 wejścia")

    response = api.post(
        f"/api/clients/{client.id}/passes/{cp.id}/top-ups",
        headers=client_headers,
        json={"entries": 1},
    )

    assert response.status_code == 403
