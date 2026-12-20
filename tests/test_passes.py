"""
Service-level tests for passes: US-01-03 to US-01-07.
These cover the business rules, including the API that SFV-5 will call.
"""

from datetime import date
from decimal import Decimal

import pytest
from conftest import OCTOBER, TODAY

from passes.exceptions import (
    ActivePassExists,
    ClientNotFound,
    ClientPassNotFound,
    InvalidValidityPeriod,
    NoActivePass,
    NoEntriesLeft,
    PassDoesNotCoverDate,
    PassTypeNotFound,
    TopUpRefused,
)
from passes.models import PassStatus
from passes.schema import PassType
from passes.service import client_pass_read, top_up_read

# --- US-01-03 Rodzaje karnetów ------------------------------------------------


def test_lists_only_available_types(db, passes, types):
    types["Kwartalny"].is_active = False
    db.commit()

    names = [t.name for t in passes.list_pass_types()]

    assert "8 wejść" in names
    assert "Kwartalny" not in names


def test_seed_is_idempotent(db, passes, types):
    passes.seed_pass_types()

    assert db.query(PassType).count() == len(types)


# --- US-01-04 Przypisywanie karnetu -------------------------------------------


def test_quantity_pass_gets_full_entries(assign):
    cp = assign("8 wejść")

    assert (cp.entries_total, cp.entries_left) == (8, 8)
    assert cp.end_date == date(2027, 1, 4)  # 30 days, the start day included


def test_time_pass_has_dates_and_no_counter(assign):
    cp = assign("Miesięczny", end=date(2026, 12, 31))

    assert cp.entries_left is None
    assert (cp.start_date, cp.end_date) == (TODAY, date(2026, 12, 31))


@pytest.mark.parametrize(
    "first", [{}, {"start": date(2027, 1, 1)}], ids=["current", "upcoming"]
)
def test_second_active_pass_rejected(assign, first):
    assign("8 wejść", **first)

    with pytest.raises(ActivePassExists, match="Klient ma już karnet w tym okresie"):
        assign("Miesięczny")


def test_expired_pass_does_not_block(assign, assign_expired):
    assign_expired("Miesięczny")

    assert assign("8 wejść").entries_left == 8


def test_used_up_pass_does_not_block(assign, use_up):
    assign("4 wejścia")
    use_up(4)

    assert assign("8 wejść").entries_left == 8


def test_end_before_start_rejected(assign):
    with pytest.raises(InvalidValidityPeriod, match="Niepoprawny okres ważności"):
        assign("8 wejść", end=date(2026, 12, 1))


@pytest.mark.parametrize(
    "period",
    [OCTOBER, {"start": date(2026, 11, 1), "end": date(2026, 12, 5)}],
    ids=["whole-period-past", "ended-yesterday"],
)
def test_already_expired_pass_rejected(assign, period):
    with pytest.raises(InvalidValidityPeriod, match="Niepoprawny okres ważności"):
        assign("8 wejść", **period)


def test_pass_ending_today_accepted(assign):
    cp = assign("Miesięczny", start=date(2026, 11, 7), end=TODAY)

    assert (cp.start_date, cp.end_date) == (date(2026, 11, 7), TODAY)


def test_unknown_client_rejected(assign):
    with pytest.raises(ClientNotFound, match="Nie znaleziono klienta"):
        assign("8 wejść", user_id=9999)


def test_admin_is_not_a_client(assign, admin):
    with pytest.raises(ClientNotFound):
        assign("8 wejść", user_id=admin.id)


def test_unavailable_type_rejected(db, assign, types):
    types["8 wejść"].is_active = False
    db.commit()

    with pytest.raises(PassTypeNotFound):
        assign("8 wejść")


# --- US-01-05 Mój karnet ------------------------------------------------------


def test_no_pass(passes, client):
    assert passes.get_current_pass(client.id) is None


def test_quantity_pass_view(passes, assign, client):
    assign("8 wejść")

    view = client_pass_read(passes.get_current_pass(client.id), TODAY)

    assert (view.entries_left, view.entries_total, view.unlimited) == (8, 8, False)
    assert view.status == PassStatus.ACTIVE


def test_time_pass_view(passes, assign, client):
    assign("Miesięczny")

    view = client_pass_read(passes.get_current_pass(client.id), TODAY)

    assert view.unlimited
    assert view.entries_left is None


@pytest.mark.parametrize(
    ("kwargs", "used", "status"),
    [
        ({"start": date(2027, 1, 1)}, 0, PassStatus.UPCOMING),
        ({}, 4, PassStatus.EXHAUSTED),
    ],
    ids=["upcoming", "exhausted"],
)
def test_pass_status(passes, assign, use_up, client, kwargs, used, status):
    assign("4 wejścia", **kwargs)
    use_up(used)

    assert client_pass_read(passes.get_current_pass(client.id), TODAY).status == status


def test_expired_pass_status(passes, assign_expired, client):
    assign_expired("4 wejścia")

    view = client_pass_read(passes.get_current_pass(client.id), TODAY)

    assert view.status == PassStatus.EXPIRED


def test_current_pass_preferred_over_expired(passes, assign, assign_expired, client):
    assign_expired("Miesięczny")
    current = assign("8 wejść")

    assert passes.get_current_pass(client.id).id == current.id


# --- US-01-06 Sprawdzanie karnetu przy zapisie --------------------------------


@pytest.mark.parametrize("type_name", ["8 wejść", "Miesięczny"])
def test_valid_pass_allows_booking(passes, assign, client, type_name):
    cp = assign(type_name)

    assert passes.check_pass(client.id, date(2026, 12, 20)).id == cp.id


def test_no_pass_rejected(passes, client):
    with pytest.raises(NoActivePass, match="Nie masz aktywnego karnetu"):
        passes.check_pass(client.id, TODAY)


def test_only_expired_pass_rejected(passes, assign_expired, client):
    assign_expired("Miesięczny")

    with pytest.raises(NoActivePass):
        passes.check_pass(client.id, TODAY)


def test_date_outside_pass_rejected(passes, assign, client):
    assign("Miesięczny", end=date(2026, 12, 31))

    with pytest.raises(PassDoesNotCoverDate, match="Karnet nie obejmuje tej daty"):
        passes.check_pass(client.id, date(2027, 1, 2))


def test_zero_entries_rejected(passes, assign, use_up, client):
    assign("4 wejścia")
    use_up(4)

    with pytest.raises(NoEntriesLeft, match="Brak wolnych wejść na karnecie"):
        passes.check_pass(client.id, TODAY)


# --- US-01-07 Zużycie i zwrot wejść -------------------------------------------


def test_booking_consumes_one_quantity_entry(db, passes, assign, client):
    cp = assign("8 wejść")

    passes.consume_entry(client.id, TODAY, reservation_id=1)
    db.commit()
    db.refresh(cp)

    assert cp.entries_left == 7


def test_time_pass_not_decremented(passes, assign, client):
    cp = assign("Miesięczny")

    usage = passes.consume_entry(client.id, TODAY, reservation_id=1)

    assert cp.entries_left is None
    assert usage.client_pass_id == cp.id


def test_failed_booking_rolled_back_by_caller(db, passes, assign, client):
    cp = assign("8 wejść")
    passes.consume_entry(client.id, TODAY, reservation_id=1)

    db.rollback()  # e.g. SFV-5 found the class full
    db.refresh(cp)

    assert cp.entries_left == 8
    assert passes.refund_entry(1) is None


def test_refund_returns_entry(db, passes, assign, client):
    cp = assign("8 wejść")
    passes.consume_entry(client.id, TODAY, reservation_id=1)

    usage = passes.refund_entry(1)
    db.commit()
    db.refresh(cp)

    assert cp.entries_left == 8
    assert usage.refunded_at is not None


def test_refund_on_time_pass_is_noop(passes, assign, client):
    cp = assign("Miesięczny")
    passes.consume_entry(client.id, TODAY, reservation_id=1)

    usage = passes.refund_entry(1)

    assert usage.refunded_at is not None
    assert cp.entries_left is None


def test_refund_without_charge_returns_none(passes):
    assert passes.refund_entry(12345) is None


def test_class_cancellation_refunds_everyone(db, passes, assign, register, client):
    other = register("ola@example.com")
    cp1 = assign("8 wejść")
    cp2 = assign("4 wejścia", user_id=other.id)
    passes.consume_entry(client.id, TODAY, reservation_id=1)
    passes.consume_entry(other.id, TODAY, reservation_id=2)

    refunded = passes.refund_entries([1, 2, 3])  # 3 was never charged
    db.commit()

    assert len(refunded) == 2
    assert (cp1.entries_left, cp2.entries_left) == (8, 4)


def test_repeated_consume_charges_once(passes, assign, client):
    cp = assign("8 wejść")

    first = passes.consume_entry(client.id, TODAY, reservation_id=1)
    again = passes.consume_entry(client.id, TODAY, reservation_id=1)

    assert first.id == again.id
    assert cp.entries_left == 7


def test_repeated_refund_returns_once(db, passes, assign, client):
    cp = assign("8 wejść")
    passes.consume_entry(client.id, TODAY, reservation_id=1)
    passes.consume_entry(client.id, TODAY, reservation_id=2)

    passes.refund_entry(1)
    passes.refund_entry(1)
    passes.consume_entry(client.id, TODAY, reservation_id=1)  # settled, no recharge
    db.commit()

    assert cp.entries_left == 7


def test_cannot_overdraw(passes, assign, use_up, client):
    assign("4 wejścia")
    use_up(4)

    with pytest.raises(NoEntriesLeft):
        passes.consume_entry(client.id, TODAY, reservation_id=99)


# --- PO decisions sfv-7, sfv-10: passes in advance -----------------------------
# "8 wejść" assigned TODAY (6.12) is valid until 4.01.


def test_pass_for_next_period_assigned_in_advance(passes, assign, client):
    assign("8 wejść")

    upcoming = assign("8 wejść", start=date(2027, 1, 5))

    assert client_pass_read(upcoming, TODAY).status == PassStatus.UPCOMING


def test_overlapping_period_rejected(assign):
    assign("8 wejść")

    with pytest.raises(ActivePassExists, match="Klient ma już karnet w tym okresie"):
        assign("8 wejść", start=date(2027, 1, 4))


def test_next_period_pass_not_usable_before_it_starts(passes, assign, use_up, client):
    """sfv-7: a January pass cannot be used for a December class."""
    assign("4 wejścia")
    use_up(4)
    january = assign("8 wejść", start=date(2027, 1, 5))

    with pytest.raises(NoEntriesLeft):
        passes.check_pass(client.id, date(2026, 12, 20))
    assert passes.check_pass(client.id, date(2027, 1, 10)).id == january.id


def test_my_pass_is_the_current_one_before_an_upcoming_one(
    passes, assign, use_up, client
):
    current = assign("4 wejścia")
    use_up(4)
    assign("8 wejść", start=date(2027, 1, 5))

    view = client_pass_read(passes.get_current_pass(client.id), TODAY)

    assert view.id == current.id
    assert view.status == PassStatus.EXHAUSTED


def test_my_pass_is_upcoming_when_nothing_is_current(passes, assign, client):
    upcoming = assign("8 wejść", start=date(2027, 1, 5))

    assert passes.get_current_pass(client.id).id == upcoming.id


# --- US-01-08 Dokupienie wejść (PO decision sfv-7) -----------------------------


@pytest.fixture
def price(monkeypatch):
    from config import settings

    monkeypatch.setattr(settings, "EXTRA_ENTRY_PRICE", Decimal("25.00"))
    return Decimal("25.00")


@pytest.fixture
def used_up(assign, use_up):
    cp = assign("4 wejścia")
    use_up(4)
    return cp


def test_top_up_adds_entries_at_set_price(db, passes, client, admin, used_up, price):
    top_up = passes.top_up(client.id, used_up.id, 3, added_by_id=admin.id)
    db.refresh(used_up)

    assert (used_up.entries_left, used_up.entries_total) == (3, 7)
    view = top_up_read(top_up)
    assert (view.entries, view.price_per_entry, view.total_price) == (3, price, 75)


def test_top_up_without_price_set(passes, client, used_up):
    view = top_up_read(passes.top_up(client.id, used_up.id, 1))

    assert (view.price_per_entry, view.total_price) == (None, None)


def test_topped_up_entries_can_be_booked_and_refunded(db, passes, client, used_up):
    passes.top_up(client.id, used_up.id, 1)

    passes.consume_entry(client.id, TODAY, reservation_id=100)
    passes.refund_entry(100)
    db.refresh(used_up)

    assert (used_up.entries_left, used_up.entries_total) == (1, 5)


def test_top_up_refused_while_entries_left(passes, assign, client):
    cp = assign("4 wejścia")

    with pytest.raises(TopUpRefused, match="Karnet ma jeszcze wolne wejścia"):
        passes.top_up(client.id, cp.id, 1)


def test_top_up_refused_for_time_pass(passes, assign, client):
    cp = assign("Miesięczny")

    with pytest.raises(TopUpRefused, match="Karnet czasowy nie ma limitu wejść"):
        passes.top_up(client.id, cp.id, 1)


def test_top_up_refused_for_expired_pass(db, passes, assign_expired, client):
    cp = assign_expired("4 wejścia")
    cp.entries_left = 0
    db.commit()

    with pytest.raises(TopUpRefused, match="Karnet wygasł"):
        passes.top_up(client.id, cp.id, 1)


def test_top_up_refused_for_someone_elses_pass(passes, register, used_up):
    other = register("ola@example.com")

    with pytest.raises(ClientPassNotFound):
        passes.top_up(other.id, used_up.id, 1)


def test_top_up_refused_when_a_new_pass_covers_the_period(
    passes, assign, client, used_up
):
    """sfv-6 let the reception sell a new pass instead; only one may be usable."""
    assign("8 wejść")

    with pytest.raises(ActivePassExists):
        passes.top_up(client.id, used_up.id, 1)
