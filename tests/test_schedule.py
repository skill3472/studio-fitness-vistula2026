"""
Service-level tests for the schedule and reservations: US-02-01 to US-02-07.
"""

from datetime import date, datetime, time, timedelta

import pytest
from conftest import NOW, TODAY, TOMORROW_18
from pydantic import ValidationError

from auth.schema import Role
from passes.exceptions import NoActivePass, NoEntriesLeft, PassDoesNotCoverDate
from schedule.exceptions import (
    AlreadyBooked,
    AlreadyCancelled,
    BookingClosed,
    CapacityBelowBooked,
    ClassAlreadyStarted,
    DeleteWithReservations,
    EndBeforeStart,
    Forbidden,
    NoFreeSpots,
    OverlappingBooking,
    ReservationNotActive,
    ReservationNotFound,
    RoomBusy,
    SessionCancelled,
    SessionInPast,
    SessionNotEditable,
    SessionNotFound,
    TimeChangeWithBookings,
    TooLateToCancel,
    TrainerBusy,
    TrainerNotFound,
)
from schedule.models import ReservationState, SessionCreate, SessionUpdate
from schedule.schema import ClassSession, ReservationStatus
from schedule.service import LATE_BOOKING_WARNING, reservation_read


@pytest.fixture
def other_client(register):
    return register("ola@example.com", first_name="Ola", last_name="Adamska")


@pytest.fixture
def other_trainer(register):
    return register("piotr@example.com", role=Role.TRAINER, first_name="Piotr")


@pytest.fixture
def new_session(class_types, rooms, trainer):
    """Builds the admin's payload for a class; tomorrow 18:00-19:00 by default."""

    def _new_session(**overrides) -> SessionCreate:
        data = {
            "class_type_id": class_types["Joga"].id,
            "trainer_id": trainer.id,
            "room_id": rooms["Sala 1"].id,
            "date": TOMORROW_18.date(),
            "start_time": time(18, 0),
            "end_time": time(19, 0),
            "capacity": 12,
        } | overrides
        return SessionCreate.model_validate(data)

    return _new_session


# --- US-02-01 Przeglądanie grafiku --------------------------------------------


def test_schedule_shows_14_days_from_now_sorted(schedule, add_session):
    later = add_session(start=datetime(2026, 12, 8, 9, 0))
    sooner = add_session(start=datetime(2026, 12, 6, 18, 0))
    last_day = add_session(start=datetime(2026, 12, 19, 21, 0))
    add_session(start=datetime(2026, 12, 20, 0, 0))  # the 15th day
    add_session(start=datetime(2026, 12, 6, 9, 30))  # already started (#5)

    ids = [s.id for s in schedule.list_schedule()]

    assert ids == [sooner.id, later.id, last_day.id]


def test_schedule_entry_shows_free_spots(schedule, add_session, client, assign):
    session = add_session(capacity=12)
    assign("8 wejść")
    schedule.book(client, session.id)

    [entry] = schedule.list_schedule()

    assert (entry.free, entry.capacity, entry.booked) == (11, 12, 1)
    assert entry.class_type.name == "Joga"
    assert entry.trainer.first_name == "Anna"
    assert entry.room.name == "Sala 1"
    assert entry.starts_at.utcoffset() == timedelta(hours=1)  # CET in December


def test_cancelled_class_stays_marked(schedule, add_session):
    session = add_session()
    schedule.cancel_session(session.id)

    [entry] = schedule.list_schedule()

    assert entry.cancelled
    assert entry.free == 0


def test_booked_by_me(schedule, add_session, client, other_client, assign):
    booked, other = add_session(), add_session(start=TOMORROW_18 + timedelta(hours=2))
    assign("8 wejść")
    schedule.book(client, booked.id)

    as_client = {s.id: s.booked_by_me for s in schedule.list_schedule(client)}
    as_other = {s.id: s.booked_by_me for s in schedule.list_schedule(other_client)}
    as_guest = {s.id: s.booked_by_me for s in schedule.list_schedule()}

    assert as_client == {booked.id: True, other.id: False}
    assert as_other == {booked.id: False, other.id: False}
    assert as_guest == {booked.id: None, other.id: None}


def test_filters(schedule, add_session, other_trainer):
    joga = add_session()
    crossfit = add_session(
        start=TOMORROW_18 + timedelta(hours=2),
        class_type="Crossfit",
        trainer_id=other_trainer.id,
    )

    by_type = schedule.list_schedule(class_type_id=crossfit.class_type_id)
    by_trainer = schedule.list_schedule(trainer_id=joga.trainer_id)
    nothing = schedule.list_schedule(
        class_type_id=crossfit.class_type_id, trainer_id=joga.trainer_id
    )

    assert [s.id for s in by_type] == [crossfit.id]
    assert [s.id for s in by_trainer] == [joga.id]
    assert nothing == []


# --- US-02-02 Zapis na zajęcia ------------------------------------------------


def test_booking_with_quantity_pass(db, schedule, add_session, client, assign):
    session = add_session()
    cp = assign("8 wejść")

    reservation, warning = schedule.book(client, session.id)
    db.refresh(cp)
    db.refresh(session)

    assert reservation.status == ReservationStatus.ACTIVE
    assert session.booked == 1
    assert cp.entries_left == 7
    assert warning is None


def test_booking_with_time_pass(db, schedule, add_session, client, assign):
    session = add_session()
    cp = assign("Miesięczny")

    schedule.book(client, session.id)
    db.refresh(cp)
    db.refresh(session)

    assert session.booked == 1
    assert cp.entries_left is None


def test_booking_without_pass(schedule, add_session, client):
    with pytest.raises(NoActivePass, match="Nie masz aktywnego karnetu"):
        schedule.book(client, add_session().id)


def test_pass_ends_before_class(schedule, add_session, client, assign):
    assign("Miesięczny", end=TODAY)

    with pytest.raises(PassDoesNotCoverDate, match="Karnet nie obejmuje tej daty"):
        schedule.book(client, add_session().id)


def test_pass_without_entries(schedule, add_session, client, assign, use_up):
    assign("4 wejścia")
    use_up(4)

    with pytest.raises(NoEntriesLeft, match="Brak wolnych wejść na karnecie"):
        schedule.book(client, add_session().id)


def test_full_class(db, schedule, add_session, client, other_client, assign):
    session = add_session(capacity=1)
    assign("8 wejść", user_id=other_client.id)
    schedule.book(other_client, session.id)
    cp = assign("8 wejść")

    with pytest.raises(NoFreeSpots, match="Brak wolnych miejsc"):
        schedule.book(client, session.id)
    db.refresh(cp)

    assert cp.entries_left == 8  # nothing charged (US-02-02, note for backend)


def test_already_booked(schedule, add_session, client, assign):
    session = add_session()
    assign("8 wejść")
    schedule.book(client, session.id)

    with pytest.raises(AlreadyBooked, match="Masz już rezerwację na te zajęcia"):
        schedule.book(client, session.id)


def test_parallel_double_booking_rolled_back(
    db, schedule, add_session, client, assign, monkeypatch
):
    """
    Two simultaneous requests of the same client both pass the read-time check;
    the database's unique index stops the second one, and nothing of it stays.
    """
    session = add_session()
    cp = assign("8 wejść")
    schedule.book(client, session.id)
    monkeypatch.setattr(schedule, "_booked_session_ids", lambda *args: set())

    with pytest.raises(AlreadyBooked):
        schedule.book(client, session.id)
    db.refresh(session)
    db.refresh(cp)

    assert (session.booked, cp.entries_left) == (1, 7)


def test_rebooking_after_cancellation(db, schedule, add_session, client, assign):
    session = add_session()
    cp = assign("8 wejść")
    first, _ = schedule.book(client, session.id)
    schedule.cancel_reservation(client, first.id)

    second, _ = schedule.book(client, session.id)
    db.refresh(cp)

    assert second.id != first.id
    assert cp.entries_left == 7  # charged again for the new reservation


def test_class_already_started(schedule, add_session, client, assign):
    session = add_session(start=NOW - timedelta(minutes=5))
    assign("8 wejść")

    with pytest.raises(BookingClosed, match="Zapisy na te zajęcia są zamknięte"):
        schedule.book(client, session.id)


def test_cancelled_class_cannot_be_booked(schedule, add_session, client, assign):
    session = add_session()
    assign("8 wejść")
    schedule.cancel_session(session.id)

    with pytest.raises(SessionCancelled, match="Zajęcia zostały odwołane"):
        schedule.book(client, session.id)


def test_overlapping_booking(schedule, add_session, client, assign, other_trainer):
    first = add_session()
    overlapping = add_session(
        start=TOMORROW_18 + timedelta(minutes=30),
        room="Sala 2",
        trainer_id=other_trainer.id,
    )
    assign("8 wejść")
    schedule.book(client, first.id)

    with pytest.raises(OverlappingBooking, match="Masz w tym czasie inne zajęcia"):
        schedule.book(client, overlapping.id)


def test_back_to_back_classes_allowed(schedule, add_session, client, assign):
    first = add_session()
    right_after = add_session(start=TOMORROW_18 + timedelta(hours=1))
    assign("8 wejść")
    schedule.book(client, first.id)

    reservation, _ = schedule.book(client, right_after.id)

    assert reservation.status == ReservationStatus.ACTIVE


def test_late_booking_warns(schedule, add_session, client, assign):
    session = add_session(start=NOW + timedelta(hours=11))
    assign("8 wejść")

    reservation, warning = schedule.book(client, session.id)

    assert reservation.status == ReservationStatus.ACTIVE
    assert warning == LATE_BOOKING_WARNING


@pytest.mark.parametrize(
    ("setup", "error"),
    [
        ("cancelled_full_no_pass", SessionCancelled),
        ("booked_full", AlreadyBooked),
        ("full_no_pass", NoActivePass),
    ],
)
def test_order_of_checks(
    schedule, add_session, client, other_client, assign, setup, error
):
    session = add_session(capacity=1)
    if setup == "booked_full":
        assign("8 wejść")
        schedule.book(client, session.id)
    else:
        assign("8 wejść", user_id=other_client.id)
        schedule.book(other_client, session.id)
    if setup == "cancelled_full_no_pass":
        schedule.cancel_session(session.id)

    with pytest.raises(error):
        schedule.book(client, session.id)


def test_only_clients_book(schedule, add_session, admin):
    with pytest.raises(Forbidden):
        schedule.book(admin, add_session().id)


def test_unknown_class(schedule, client):
    with pytest.raises(SessionNotFound):
        schedule.book(client, 999)


# --- US-02-03 Anulowanie rezerwacji -------------------------------------------


@pytest.fixture
def booked(schedule, add_session, client, assign):
    """The default client booked a class tomorrow 18:00 with an "8 wejść" pass."""
    session = add_session()
    client_pass = assign("8 wejść")
    reservation, _ = schedule.book(client, session.id)
    return reservation, session, client_pass


def test_client_cancels_in_time(db, schedule, client, booked):
    reservation, session, cp = booked

    schedule.cancel_reservation(client, reservation.id)
    db.refresh(cp)

    assert reservation.status == ReservationStatus.CANCELLED
    assert reservation.cancelled_by_id == client.id
    assert session.booked == 0
    assert cp.entries_left == 8


def test_client_cancels_exactly_12_hours_before(schedule, client, booked, at):
    reservation, session, _ = booked
    at(session.starts_at - timedelta(hours=12))

    schedule.cancel_reservation(client, reservation.id)

    assert reservation.status == ReservationStatus.CANCELLED


def test_client_too_late(schedule, client, booked, at):
    reservation, session, _ = booked
    at(session.starts_at - timedelta(hours=11, minutes=59))

    with pytest.raises(TooLateToCancel, match="Za późno na anulowanie"):
        schedule.cancel_reservation(client, reservation.id)


def test_admin_cancels_late_keeps_entry(db, schedule, admin, booked, at):
    """PO decision sfv-15: below 12 h the spot comes back, the entry does not."""
    reservation, session, cp = booked
    at(session.starts_at - timedelta(minutes=10))

    _, returned = schedule.cancel_reservation(admin, reservation.id)
    db.refresh(cp)
    db.refresh(session)

    assert reservation.status == ReservationStatus.CANCELLED
    assert reservation.cancelled_by_id == admin.id
    assert session.booked == 0
    assert (returned, cp.entries_left) == (False, 7)


def test_admin_cancels_late_with_exception(db, schedule, admin, booked, at):
    reservation, session, cp = booked
    at(session.starts_at - timedelta(minutes=10))

    _, returned = schedule.cancel_reservation(
        admin, reservation.id, refund_exception=True
    )
    db.refresh(cp)

    assert (returned, cp.entries_left) == (True, 8)


def test_admin_cancels_in_time_returns_entry(db, schedule, admin, booked):
    reservation, _, cp = booked

    _, returned = schedule.cancel_reservation(admin, reservation.id)
    db.refresh(cp)

    assert (returned, cp.entries_left) == (True, 8)


def test_late_cancellation_without_refund_is_final(
    db, schedule, passes, admin, booked, at
):
    """The kept entry is not returned later by another refund of that reservation."""
    reservation, session, cp = booked
    at(session.starts_at - timedelta(minutes=10))
    schedule.cancel_reservation(admin, reservation.id)

    with pytest.raises(ReservationNotActive):
        schedule.cancel_reservation(admin, reservation.id, refund_exception=True)
    db.refresh(cp)

    assert cp.entries_left == 7


@pytest.mark.parametrize("who", ["client", "admin"])
def test_cannot_cancel_after_start(schedule, booked, at, request, who):
    reservation, session, _ = booked
    at(session.starts_at)

    with pytest.raises(ClassAlreadyStarted):
        schedule.cancel_reservation(request.getfixturevalue(who), reservation.id)


def test_cannot_cancel_twice(db, schedule, client, booked):
    reservation, _, cp = booked
    schedule.cancel_reservation(client, reservation.id)

    with pytest.raises(ReservationNotActive):
        schedule.cancel_reservation(client, reservation.id)
    db.refresh(cp)

    assert cp.entries_left == 8


def test_cannot_cancel_class_cancelled_reservation(schedule, client, booked):
    reservation, session, _ = booked
    schedule.cancel_session(session.id)

    with pytest.raises(ReservationNotActive):
        schedule.cancel_reservation(client, reservation.id)


def test_cannot_cancel_someone_elses(schedule, other_client, booked):
    reservation, _, _ = booked

    with pytest.raises(Forbidden, match="Brak uprawnień"):
        schedule.cancel_reservation(other_client, reservation.id)


def test_cancel_unknown_reservation(schedule, client):
    with pytest.raises(ReservationNotFound):
        schedule.cancel_reservation(client, 999)


# --- US-02-04 Moje rezerwacje -------------------------------------------------


def test_my_reservations_with_statuses(
    schedule, add_session, client, other_client, assign, at
):
    assign("8 wejść")
    assign("8 wejść", user_id=other_client.id)
    past = add_session(start=NOW + timedelta(hours=1))
    cancelled = add_session(start=TOMORROW_18)
    class_cancelled = add_session(start=TOMORROW_18 + timedelta(days=1))
    late = add_session(start=TOMORROW_18 + timedelta(days=2))
    upcoming = add_session(start=TOMORROW_18 + timedelta(days=3))
    reservations = {
        s.id: schedule.book(client, s.id)[0]
        for s in (past, cancelled, class_cancelled, late, upcoming)
    }
    schedule.book(other_client, upcoming.id)
    schedule.cancel_reservation(client, reservations[cancelled.id].id)
    schedule.cancel_session(class_cancelled.id)
    now = late.starts_at - timedelta(hours=2)
    at(now)

    views = [reservation_read(r, now) for r in schedule.list_reservations(client.id)]

    assert [(v.session.id, v.status, v.cancellable) for v in views] == [
        (past.id, ReservationState.COMPLETED, False),
        (cancelled.id, ReservationState.CANCELLED, False),
        (class_cancelled.id, ReservationState.CLASS_CANCELLED, False),
        (late.id, ReservationState.ACTIVE, False),
        (upcoming.id, ReservationState.ACTIVE, True),
    ]


def test_no_reservations(schedule, client):
    assert schedule.list_reservations(client.id) == []


# --- US-02-05 Zarządzanie grafikiem -------------------------------------------


def test_create_session(schedule, new_session):
    session = schedule.create_session(new_session())

    assert [s.id for s in schedule.list_schedule()] == [session.id]
    assert (session.starts_at, session.booked) == (TOMORROW_18, 0)


def test_session_in_past(schedule, new_session):
    with pytest.raises(SessionInPast, match="Nie można dodać zajęć w przeszłości"):
        schedule.create_session(new_session(date=TODAY, start_time=time(9, 0)))


@pytest.mark.parametrize("end", [time(17, 0), time(18, 0)])
def test_end_not_after_start(schedule, new_session, end):
    with pytest.raises(EndBeforeStart):
        schedule.create_session(new_session(end_time=end))


@pytest.mark.parametrize("capacity", [0, -1])
def test_capacity_at_least_one(new_session, capacity):
    with pytest.raises(
        ValidationError, match="Limit miejsc musi wynosić co najmniej 1"
    ):
        new_session(capacity=capacity)


def test_trainer_must_be_a_trainer(schedule, new_session, client):
    with pytest.raises(TrainerNotFound):
        schedule.create_session(new_session(trainer_id=client.id))


def test_trainer_busy(schedule, new_session, rooms):
    schedule.create_session(new_session())

    with pytest.raises(TrainerBusy, match="Trener jest zajęty w tym czasie"):
        schedule.create_session(
            new_session(
                room_id=rooms["Sala 2"].id,
                start_time=time(18, 30),
                end_time=time(19, 30),
            )
        )


def test_room_busy(schedule, new_session, other_trainer):
    schedule.create_session(new_session())

    with pytest.raises(RoomBusy, match="Sala jest zajęta w tym czasie"):
        schedule.create_session(new_session(trainer_id=other_trainer.id))


def test_cancelled_class_frees_trainer_and_room(schedule, new_session):
    schedule.cancel_session(schedule.create_session(new_session()).id)

    assert schedule.create_session(new_session()).id


def test_back_to_back_sessions(schedule, new_session):
    schedule.create_session(new_session())

    assert schedule.create_session(
        new_session(start_time=time(19, 0), end_time=time(20, 0))
    ).id


@pytest.fixture
def with_booking(schedule, add_session, client, assign):
    session = add_session(capacity=3)
    assign("8 wejść")
    reservation, _ = schedule.book(client, session.id)
    return session, reservation


@pytest.mark.parametrize("capacity", [10, 1])
def test_change_capacity(schedule, with_booking, capacity):
    session, _ = with_booking

    updated = schedule.update_session(session.id, SessionUpdate(capacity=capacity))

    assert updated.capacity == capacity


def test_capacity_below_booked(schedule, with_booking, other_client, assign):
    session, _ = with_booking
    assign("8 wejść", user_id=other_client.id)
    schedule.book(other_client, session.id)

    with pytest.raises(CapacityBelowBooked):
        schedule.update_session(session.id, SessionUpdate(capacity=1))


def test_change_time_without_bookings(schedule, add_session):
    session = add_session()

    updated = schedule.update_session(
        session.id, SessionUpdate(date=date(2026, 12, 9), start_time=time(17, 0))
    )

    assert (updated.starts_at, updated.ends_at) == (
        datetime(2026, 12, 9, 17, 0),
        datetime(2026, 12, 9, 19, 0),
    )


@pytest.mark.parametrize(
    "change",
    [
        {"date": date(2026, 12, 9)},
        {"start_time": time(17, 30)},
        {"end_time": time(19, 30)},
    ],
)
def test_change_time_with_bookings(schedule, with_booking, change):
    session, _ = with_booking

    with pytest.raises(
        TimeChangeWithBookings, match="Odwołaj zajęcia i dodaj nowy termin"
    ):
        schedule.update_session(session.id, SessionUpdate(**change))


def test_change_trainer_and_room_keeps_bookings(
    schedule, with_booking, other_trainer, rooms
):
    session, reservation = with_booking

    updated = schedule.update_session(
        session.id,
        SessionUpdate(trainer_id=other_trainer.id, room_id=rooms["Sala 2"].id),
    )

    assert (updated.trainer_id, updated.room.name) == (other_trainer.id, "Sala 2")
    assert reservation.status == ReservationStatus.ACTIVE
    assert updated.booked == 1


def test_unchanged_time_does_not_conflict_with_itself(schedule, with_booking):
    session, _ = with_booking

    updated = schedule.update_session(
        session.id, SessionUpdate(start_time=time(18, 0), capacity=5)
    )

    assert updated.capacity == 5


def test_cancelled_or_started_class_not_editable(schedule, add_session):
    cancelled = add_session()
    schedule.cancel_session(cancelled.id)
    started = add_session(start=NOW - timedelta(minutes=1))

    for session in (cancelled, started):
        with pytest.raises(SessionNotEditable):
            schedule.update_session(session.id, SessionUpdate(capacity=5))


def test_delete_session_without_reservations(db, schedule, add_session):
    session = add_session()

    schedule.delete_session(session.id)

    assert db.get(ClassSession, session.id) is None


def test_delete_session_with_cancelled_reservation(schedule, client, with_booking):
    session, reservation = with_booking
    schedule.cancel_reservation(client, reservation.id)

    with pytest.raises(DeleteWithReservations, match="Odwołaj zajęcia zamiast usuwać"):
        schedule.delete_session(session.id)


# --- US-02-06 Odwołanie zajęć -------------------------------------------------


def test_cancel_class_with_bookings(
    db, schedule, add_session, client, other_client, assign
):
    session = add_session()
    cp1 = assign("8 wejść")
    cp2 = assign("Miesięczny", user_id=other_client.id)
    r1, _ = schedule.book(client, session.id)
    r2, _ = schedule.book(other_client, session.id)

    schedule.cancel_session(session.id)
    for obj in (r1, r2, cp1, cp2):
        db.refresh(obj)

    assert session.is_cancelled
    assert (r1.status, r2.status) == (ReservationStatus.CLASS_CANCELLED,) * 2
    assert (cp1.entries_left, cp2.entries_left) == (8, None)


def test_cancel_class_without_bookings(schedule, add_session):
    session = add_session()

    assert schedule.cancel_session(session.id).is_cancelled


def test_cancel_class_twice(schedule, add_session):
    session = add_session()
    schedule.cancel_session(session.id)

    with pytest.raises(AlreadyCancelled):
        schedule.cancel_session(session.id)


def test_cancel_started_class(schedule, add_session):
    session = add_session(start=NOW - timedelta(minutes=1))

    with pytest.raises(ClassAlreadyStarted):
        schedule.cancel_session(session.id)


# --- US-02-07 Lista uczestników -----------------------------------------------


@pytest.fixture
def class_with_participants(
    schedule, add_session, client, other_client, register, assign
):
    session = add_session()
    third = register("zenon@example.com", first_name="Zenon", last_name="Zieliński")
    for user in (client, other_client, third):
        assign("8 wejść", user_id=user.id)
        schedule.book(user, session.id)
    third_reservation = schedule.list_reservations(third.id)[0]
    schedule.cancel_reservation(third, third_reservation.id)
    return session


@pytest.mark.parametrize("who", ["trainer", "admin"])
def test_participants(schedule, class_with_participants, request, who):
    session, reservations = schedule.list_participants(
        request.getfixturevalue(who), class_with_participants.id
    )

    assert [r.user.last_name for r in reservations] == ["Adamska", "Kowalski"]
    assert session.booked == 2


def test_no_participants(schedule, add_session, trainer):
    _, reservations = schedule.list_participants(trainer, add_session().id)

    assert reservations == []


@pytest.mark.parametrize("who", ["other_trainer", "client"])
def test_participants_forbidden(schedule, class_with_participants, request, who):
    with pytest.raises(Forbidden):
        schedule.list_participants(
            request.getfixturevalue(who), class_with_participants.id
        )
