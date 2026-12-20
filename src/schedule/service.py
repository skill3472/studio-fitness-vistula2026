from datetime import UTC, datetime, time, timedelta
from typing import cast
from zoneinfo import ZoneInfo

from sqlalchemy import CursorResult, Select, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from auth.models import User as UserSchema
from auth.schema import Role, User
from common.mail import Mail
from config import settings
from passes.service import PassService
from schedule.exceptions import (
    AlreadyBooked,
    AlreadyCancelled,
    AlreadyTrainer,
    BookingClosed,
    CapacityBelowBooked,
    ClassAlreadyStarted,
    ClassTypeNotFound,
    ClientChangeWithBookings,
    ClientHasUpcomingClasses,
    ClientNotFound,
    DeleteWithReservations,
    EndBeforeStart,
    Forbidden,
    NoFreeSpots,
    NotAClient,
    OverlappingBooking,
    PersonalSessionCapacity,
    ReservationNotActive,
    ReservationNotFound,
    RoomBusy,
    RoomNotFound,
    SessionCancelled,
    SessionInPast,
    SessionNotEditable,
    SessionNotFound,
    TimeChangeWithBookings,
    TooLateToCancel,
    TrainerBusy,
    TrainerHasUpcomingClasses,
    TrainerNotFound,
    UserNotFound,
)
from schedule.models import (
    ClassTypeRead,
    ReservationRead,
    ReservationState,
    RoomRead,
    SessionClientRead,
    SessionCreate,
    SessionRead,
    SessionUpdate,
    TrainerRead,
)
from schedule.schema import (
    ClassSession,
    ClassType,
    Reservation,
    ReservationStatus,
    Room,
)

# Loaded on startup when the tables are empty (Z7).
DEFAULT_CLASS_TYPES = [
    "Joga",
    "Pilates",
    "Crossfit",
    "Zumba",
    "Stretching",
    "Trening personalny",
]
DEFAULT_ROOMS = ["Sala 1", "Sala 2", "Strefa crossfit", "Sala treningu personalnego"]

SCHEDULE_DAYS = 14  # Z3
CANCEL_LIMIT = timedelta(hours=12)  # BR-07
LATE_BOOKING_WARNING = (
    "Do zajęć zostało mniej niż 12 h, więc tej rezerwacji nie da się już anulować"
)
MONTHS = [
    "stycznia",
    "lutego",
    "marca",
    "kwietnia",
    "maja",
    "czerwca",
    "lipca",
    "sierpnia",
    "września",
    "października",
    "listopada",
    "grudnia",
]


def now() -> datetime:
    """
    Current wall-clock time in the studio's timezone, without tzinfo, as class
    times are stored.
    """
    return datetime.now(ZoneInfo(settings.TIMEZONE)).replace(tzinfo=None)


def localize(value: datetime) -> datetime:
    """Attaches the studio's timezone to a stored (wall-clock) time."""
    return value.replace(tzinfo=ZoneInfo(settings.TIMEZONE))


def time_until(start: datetime, at: datetime) -> timedelta:
    """
    Real time between two wall-clock times; correct also across a DST change.
    """
    return localize(start).astimezone(UTC) - localize(at).astimezone(UTC)


def reservation_state(reservation: Reservation, at: datetime) -> ReservationState:
    if reservation.status != ReservationStatus.ACTIVE:
        return ReservationState(reservation.status.value)
    if reservation.class_session.ends_at <= at:
        return ReservationState.COMPLETED
    return ReservationState.ACTIVE


def client_can_cancel(reservation: Reservation, at: datetime) -> bool:
    """BR-07: active, and the class starts in at least 12 h."""
    return (
        reservation.status == ReservationStatus.ACTIVE
        and time_until(reservation.class_session.starts_at, at) >= CANCEL_LIMIT
    )


def session_read(
    session: ClassSession, booked_by_me: bool | None = None
) -> SessionRead:
    return SessionRead(
        id=session.id,
        class_type=ClassTypeRead.model_validate(session.class_type),
        trainer=TrainerRead.model_validate(session.trainer),
        room=RoomRead.model_validate(session.room),
        starts_at=localize(session.starts_at),
        ends_at=localize(session.ends_at),
        capacity=session.capacity,
        client=(
            SessionClientRead.model_validate(session.client) if session.client else None
        ),
        booked=session.booked,
        free=0 if session.is_cancelled else session.capacity - session.booked,
        cancelled=session.is_cancelled,
        booked_by_me=booked_by_me,
    )


def reservation_read(
    reservation: Reservation, at: datetime | None = None
) -> ReservationRead:
    at = at or now()
    return ReservationRead(
        id=reservation.id,
        status=reservation_state(reservation, at),
        session=session_read(
            reservation.class_session,
            booked_by_me=reservation.status == ReservationStatus.ACTIVE,
        ),
        created_at=reservation.created_at,
        cancelled_at=reservation.cancelled_at,
        cancellable=client_can_cancel(reservation, at),
    )


def _rowcount(result) -> int:
    return cast(CursorResult, result).rowcount


def can_see(session: ClassSession, user: UserSchema | None) -> bool:
    """
    PO decision sfv-19: a personal training is seen only by its client, its
    trainer and admins. Other classes are seen by everyone.
    """
    if not session.is_personal:
        return True
    if user is None:
        return False
    return user.is_admin or user.id in (session.client_id, session.trainer_id)


def class_cancelled_mail(session: ClassSession, user: User, booked: bool) -> Mail:
    """The e-mail sent to a client when a class is cancelled (sfv-16)."""
    start = session.starts_at
    when = f"{start.day} {MONTHS[start.month - 1]} o {start:%H:%M}"
    name = session.class_type.name
    trainer = f"{session.trainer.first_name} {session.trainer.last_name}"
    if booked:
        reservation = (
            "Twoja rezerwacja ma teraz status „Odwołana”. Jeśli zajęcia zużyły "
            "wejście z karnetu, wejście już do niego wróciło."
        )
    else:
        reservation = (
            "Nie byłeś(-aś) jeszcze zapisany(-a), więc nic więcej się nie zmienia."
        )
    body = (
        f"Dzień dobry {user.first_name},\n\n"
        f"zajęcia {name} zaplanowane na {when} (trener: {trainer}, "
        f"{session.room.name}) zostały odwołane.\n\n"
        f"{reservation}\n\n"
        "Przepraszamy za utrudnienia.\n"
        "Studio Fitness Vistula"
    )
    return Mail(
        to=user.username, subject=f"Zajęcia odwołane: {name}, {when}", body=body
    )


class ScheduleService:
    """
    Service handling the class schedule and reservations (SFV-5).

    Every method that changes data commits on its own. Booking, cancelling a
    reservation and cancelling a class change the spot counter, the reservations
    and the client's pass in one transaction, rolled back as a whole on failure.
    """

    def __init__(self, db: Session):
        self.db: Session = db

    # --- Dictionaries (Z7) -----------------------------------------------------

    def seed(self) -> None:
        """Loads the default class types and rooms into empty tables."""
        if self.db.execute(select(ClassType.id).limit(1)).first() is None:
            self.db.add_all(ClassType(name=name) for name in DEFAULT_CLASS_TYPES)
        if self.db.execute(select(Room.id).limit(1)).first() is None:
            self.db.add_all(Room(name=name) for name in DEFAULT_ROOMS)
        self.db.commit()

    def list_class_types(self) -> list[ClassType]:
        return list(
            self.db.execute(select(ClassType).order_by(ClassType.name)).scalars()
        )

    def list_rooms(self) -> list[Room]:
        return list(self.db.execute(select(Room).order_by(Room.name)).scalars())

    def list_trainers(self) -> list[User]:
        return list(
            self.db.execute(
                select(User)
                .where(User.role == Role.TRAINER)
                .order_by(User.last_name, User.first_name, User.id)
            ).scalars()
        )

    # --- Trainer role (US-02-08, PO decision SFV-62) ---------------------------

    def grant_trainer(self, user_id: int) -> User:
        """
        Makes a client a trainer.

        Args:
            user_id (int): The client's account

        Returns:
            User: The account, now with the trainer role

        Raises:
            UserNotFound: The account does not exist
            AlreadyTrainer: The user is a trainer already
            NotAClient: The user is an admin (one role at a time)
            ClientHasUpcomingClasses: The client has an active reservation or a
                personal training that has not ended

        Notes:
            - The client's passes stay; they work again if the role is taken back.
            - The checks are repeated in the UPDATE, so a booking made at the same
              time cannot slip through.
        """
        current = now()
        booked = (
            select(Reservation.id)
            .join(ClassSession, Reservation.class_session_id == ClassSession.id)
            .where(
                Reservation.user_id == user_id,
                Reservation.status == ReservationStatus.ACTIVE,
                ClassSession.ends_at > current,
            )
        )
        personal = select(ClassSession.id).where(
            ClassSession.client_id == user_id,
            ClassSession.cancelled_at.is_(None),
            ClassSession.ends_at > current,
        )
        result = self.db.execute(
            update(User)
            .where(
                User.id == user_id,
                User.role == Role.CLIENT,
                ~booked.exists(),
                ~personal.exists(),
            )
            .values(role=Role.TRAINER)
            .execution_options(synchronize_session=False)
        )
        if _rowcount(result) != 1:
            self.db.rollback()
            user = self.db.get(User, user_id)
            if user is None:
                raise UserNotFound()
            if user.role == Role.TRAINER:
                raise AlreadyTrainer()
            if user.role != Role.CLIENT:
                raise NotAClient()
            raise ClientHasUpcomingClasses()
        self.db.commit()
        # The commit expired the session's objects, so this reads the new role.
        user = self.db.get(User, user_id)
        assert user is not None
        return user

    def revoke_trainer(self, user_id: int) -> None:
        """
        Takes the trainer role back; the account becomes a client again.

        Args:
            user_id (int): The trainer's account

        Raises:
            TrainerNotFound: The account does not exist or is not a trainer
            TrainerHasUpcomingClasses: The trainer has a class that is not
                cancelled and has not ended (SFV-62 #2)

        Notes:
            - Past and cancelled classes keep the trainer (SFV-62 #3).
        """
        upcoming = select(ClassSession.id).where(
            ClassSession.trainer_id == user_id,
            ClassSession.cancelled_at.is_(None),
            ClassSession.ends_at > now(),
        )
        result = self.db.execute(
            update(User)
            .where(User.id == user_id, User.role == Role.TRAINER, ~upcoming.exists())
            .values(role=Role.CLIENT)
            .execution_options(synchronize_session=False)
        )
        if _rowcount(result) != 1:
            self.db.rollback()
            user = self.db.get(User, user_id)
            if user is None or user.role != Role.TRAINER:
                raise TrainerNotFound()
            raise TrainerHasUpcomingClasses()
        self.db.commit()

    # --- Schedule (US-02-01) ---------------------------------------------------

    def list_schedule(
        self,
        user: UserSchema | None = None,
        class_type_id: int | None = None,
        trainer_id: int | None = None,
    ) -> list[SessionRead]:
        """
        Classes from now until the end of the 14th day (today included), by start
        time. Classes that have started are left out; cancelled ones stay, marked.
        """
        current = now()
        window_end = datetime.combine(
            current.date() + timedelta(days=SCHEDULE_DAYS), time.min
        )
        query = select(ClassSession).where(
            ClassSession.starts_at > current, ClassSession.starts_at < window_end
        )
        if class_type_id is not None:
            query = query.where(ClassSession.class_type_id == class_type_id)
        if trainer_id is not None:
            query = query.where(ClassSession.trainer_id == trainer_id)
        query = self._visible(query, user)
        sessions = list(
            self.db.execute(
                query.order_by(ClassSession.starts_at, ClassSession.id)
            ).scalars()
        )

        if user is None:
            return [session_read(s) for s in sessions]
        mine = self._booked_session_ids(user.id, [s.id for s in sessions])
        return [session_read(s, booked_by_me=s.id in mine) for s in sessions]

    def get_session(self, session_id: int) -> ClassSession:
        session = self.db.get(ClassSession, session_id)
        if session is None:
            raise SessionNotFound()
        return session

    @staticmethod
    def _visible(query: Select, user: UserSchema | None) -> Select:
        """Leaves out personal trainings the user may not see (see `can_see`)."""
        if user is not None and user.is_admin:
            return query
        if user is None:
            return query.where(ClassSession.client_id.is_(None))
        return query.where(
            or_(
                ClassSession.client_id.is_(None),
                ClassSession.client_id == user.id,
                ClassSession.trainer_id == user.id,
            )
        )

    def get_visible_session(
        self, session_id: int, user: UserSchema | None
    ) -> ClassSession:
        """
        A class the user may see. Someone else's personal training is reported as
        not found, so its existence is not revealed (sfv-19).

        Raises:
            SessionNotFound: The class does not exist or the user may not see it
        """
        session = self.get_session(session_id)
        if not can_see(session, user):
            raise SessionNotFound()
        return session

    def get_session_read(
        self, session_id: int, user: UserSchema | None = None
    ) -> SessionRead:
        session = self.get_visible_session(session_id, user)
        if user is None:
            return session_read(session)
        return session_read(
            session, booked_by_me=bool(self._booked_session_ids(user.id, [session.id]))
        )

    def _booked_session_ids(self, user_id: int, session_ids: list[int]) -> set[int]:
        if not session_ids:
            return set()
        return set(
            self.db.execute(
                select(Reservation.class_session_id).where(
                    Reservation.user_id == user_id,
                    Reservation.status == ReservationStatus.ACTIVE,
                    Reservation.class_session_id.in_(session_ids),
                )
            ).scalars()
        )

    # --- Managing the schedule (US-02-05) --------------------------------------

    def create_session(self, data: SessionCreate) -> ClassSession:
        """
        Adds a class to the schedule.

        Raises:
            ClassTypeNotFound: The class type does not exist
            TrainerNotFound: The user does not exist or is not a trainer
            RoomNotFound: The room does not exist
            ClientNotFound: The client of a personal training does not exist (sfv-19)
            PersonalSessionCapacity: A personal training with capacity other than 1
            SessionInPast: The class would start in the past (US-02-05 #3)
            EndBeforeStart: The end is not after the start (US-02-05 #5)
            TrainerBusy: The trainer has another class at that time (US-02-05 #6)
            RoomBusy: The room is taken at that time (US-02-05 #7)
        """
        starts_at = datetime.combine(data.date, data.start_time)
        ends_at = datetime.combine(data.date, data.end_time)
        self._check_references(data.class_type_id, data.trainer_id, data.room_id)
        self._check_personal(data.client_id, data.capacity)
        self._check_period(starts_at, ends_at)
        self._check_conflicts(data.trainer_id, data.room_id, starts_at, ends_at)

        session = ClassSession(
            class_type_id=data.class_type_id,
            trainer_id=data.trainer_id,
            room_id=data.room_id,
            client_id=data.client_id,
            starts_at=starts_at,
            ends_at=ends_at,
            capacity=data.capacity,
            booked=0,
        )
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    def update_session(self, session_id: int, data: SessionUpdate) -> ClassSession:
        """
        Changes a class. Bookings stay when the trainer or room changes (US-02-05 #13).

        Raises:
            SessionNotFound: The class does not exist
            SessionNotEditable: The class has started or was cancelled
            ClassTypeNotFound: The new class type does not exist
            TrainerNotFound: The new trainer does not exist
            RoomNotFound: The new room does not exist
            ClientNotFound: The new client of a personal training does not exist
            PersonalSessionCapacity: A personal training with capacity other than 1
            TimeChangeWithBookings: The date or time changes and someone is booked (BR-10)
            ClientChangeWithBookings: The client changes and someone is booked
            SessionInPast: The new time is in the past
            EndBeforeStart: The new end is not after the new start
            CapacityBelowBooked: The new capacity is below the number booked (BR-09)
            TrainerBusy: The trainer has another class at that time
            RoomBusy: The room is taken at that time
        """
        session = self.get_session(session_id)
        if session.is_cancelled or session.starts_at <= now():
            raise SessionNotEditable()

        changes = data.model_dump(exclude_none=True)
        class_type_id = changes.get("class_type_id", session.class_type_id)
        trainer_id = changes.get("trainer_id", session.trainer_id)
        room_id = changes.get("room_id", session.room_id)
        capacity = changes.get("capacity", session.capacity)
        # An explicit null clears the client, so look at the fields that were sent.
        client_id = (
            data.client_id
            if "client_id" in data.model_fields_set
            else session.client_id
        )
        client_changed = client_id != session.client_id
        day = changes.get("date", session.starts_at.date())
        starts_at = datetime.combine(
            day, changes.get("start_time", session.starts_at.time())
        )
        ends_at = datetime.combine(day, changes.get("end_time", session.ends_at.time()))
        time_changed = (starts_at, ends_at) != (session.starts_at, session.ends_at)

        self._check_references(class_type_id, trainer_id, room_id)
        self._check_personal(client_id, capacity)
        if time_changed:
            if session.booked > 0:
                raise TimeChangeWithBookings()
            self._check_period(starts_at, ends_at)
        if client_changed and session.booked > 0:
            raise ClientChangeWithBookings()
        if capacity < session.booked:
            raise CapacityBelowBooked()
        self._check_conflicts(trainer_id, room_id, starts_at, ends_at, session.id)

        # Guards repeated in the UPDATE, in case someone books meanwhile.
        query = update(ClassSession).where(
            ClassSession.id == session.id, ClassSession.cancelled_at.is_(None)
        )
        if time_changed or client_changed:
            query = query.where(ClassSession.booked == 0)
        query = query.where(ClassSession.booked <= capacity)
        result = self.db.execute(
            query.values(
                class_type_id=class_type_id,
                trainer_id=trainer_id,
                room_id=room_id,
                client_id=client_id,
                starts_at=starts_at,
                ends_at=ends_at,
                capacity=capacity,
            ).execution_options(synchronize_session=False)
        )
        if _rowcount(result) != 1:
            self.db.rollback()
            self.db.refresh(session)
            if session.is_cancelled:
                raise SessionNotEditable()
            if time_changed and session.booked > 0:
                raise TimeChangeWithBookings()
            if client_changed and session.booked > 0:
                raise ClientChangeWithBookings()
            raise CapacityBelowBooked()
        self.db.commit()
        self.db.refresh(session)
        return session

    def delete_session(self, session_id: int) -> None:
        """
        Removes a class that nobody ever booked (BR-08).

        Raises:
            SessionNotFound: The class does not exist
            DeleteWithReservations: The class has (or had) reservations (US-02-05 #15)
        """
        session = self.get_session(session_id)
        has_reservations = self.db.execute(
            select(Reservation.id)
            .where(Reservation.class_session_id == session.id)
            .limit(1)
        ).first()
        if has_reservations is not None:
            raise DeleteWithReservations()
        self.db.delete(session)
        self.db.commit()

    def _check_references(
        self, class_type_id: int, trainer_id: int, room_id: int
    ) -> None:
        if self.db.get(ClassType, class_type_id) is None:
            raise ClassTypeNotFound()
        trainer = self.db.get(User, trainer_id)
        if trainer is None or trainer.role != Role.TRAINER:
            raise TrainerNotFound()
        if self.db.get(Room, room_id) is None:
            raise RoomNotFound()

    def _check_personal(self, client_id: int | None, capacity: int) -> None:
        """A personal training is for one existing client (sfv-19)."""
        if client_id is None:
            return
        client = self.db.get(User, client_id)
        if client is None or client.role != Role.CLIENT:
            raise ClientNotFound()
        if capacity != 1:
            raise PersonalSessionCapacity()

    @staticmethod
    def _check_period(starts_at: datetime, ends_at: datetime) -> None:
        if starts_at <= now():
            raise SessionInPast()
        if ends_at <= starts_at:
            raise EndBeforeStart()

    def _check_conflicts(
        self,
        trainer_id: int,
        room_id: int,
        starts_at: datetime,
        ends_at: datetime,
        exclude_id: int | None = None,
    ) -> None:
        overlapping = select(ClassSession.id).where(
            ClassSession.cancelled_at.is_(None),
            ClassSession.starts_at < ends_at,
            ClassSession.ends_at > starts_at,
        )
        if exclude_id is not None:
            overlapping = overlapping.where(ClassSession.id != exclude_id)
        if self._exists(overlapping.where(ClassSession.trainer_id == trainer_id)):
            raise TrainerBusy()
        if self._exists(overlapping.where(ClassSession.room_id == room_id)):
            raise RoomBusy()

    def _exists(self, query: Select) -> bool:
        return self.db.execute(query.limit(1)).first() is not None

    # --- Cancelling a class (US-02-06) -----------------------------------------

    def cancel_session(self, session_id: int) -> ClassSession:
        """
        Cancels a class: its active reservations become "Odwołana" and their
        entries are returned.

        Raises:
            SessionNotFound: The class does not exist
            AlreadyCancelled: The class is already cancelled (US-02-06 #5)
            ClassAlreadyStarted: The class has started or ended (US-02-06 #4)
        """
        session = self.get_session(session_id)
        if session.is_cancelled:
            raise AlreadyCancelled()
        if session.starts_at <= now():
            raise ClassAlreadyStarted()

        cancelled_at = datetime.now(UTC)
        try:
            # Taking the row first makes a booking that runs at the same time
            # either finish before (and get cancelled here) or fail.
            result = self.db.execute(
                update(ClassSession)
                .where(
                    ClassSession.id == session.id, ClassSession.cancelled_at.is_(None)
                )
                .values(cancelled_at=cancelled_at, booked=0)
                .execution_options(synchronize_session=False)
            )
            if _rowcount(result) != 1:
                raise AlreadyCancelled()

            reservation_ids = list(
                self.db.execute(
                    select(Reservation.id).where(
                        Reservation.class_session_id == session.id,
                        Reservation.status == ReservationStatus.ACTIVE,
                    )
                ).scalars()
            )
            if reservation_ids:
                self.db.execute(
                    update(Reservation)
                    .where(Reservation.id.in_(reservation_ids))
                    .values(
                        status=ReservationStatus.CLASS_CANCELLED,
                        cancelled_at=cancelled_at,
                    )
                    .execution_options(synchronize_session=False)
                )
                PassService(self.db).refund_entries(reservation_ids)
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise
        self.db.refresh(session)
        return session

    def class_cancelled_mails(self, session: ClassSession) -> list[Mail]:
        """
        E-mails about a cancelled class (PO decision sfv-16): to every client
        whose reservation became "Odwołana", and to the client of a personal
        training even if they had not booked it yet.
        """
        booked = list(
            self.db.execute(
                select(User)
                .join(Reservation, Reservation.user_id == User.id)
                .where(
                    Reservation.class_session_id == session.id,
                    Reservation.status == ReservationStatus.CLASS_CANCELLED,
                )
                .order_by(User.id)
            )
            .scalars()
            .unique()
        )
        mails = [class_cancelled_mail(session, user, booked=True) for user in booked]
        if session.client is not None and session.client_id not in {
            u.id for u in booked
        }:
            mails.append(class_cancelled_mail(session, session.client, booked=False))
        return mails

    # --- Booking (US-02-02) ----------------------------------------------------

    def book(self, user: UserSchema, session_id: int) -> tuple[Reservation, str | None]:
        """
        Books a class for a client, in the order of checks from US-02-02.

        Returns:
            tuple[Reservation, str | None]: The reservation, and a warning when it
                can no longer be cancelled (booked less than 12 h before, #13)

        Raises:
            Forbidden: The user is not a client
            SessionNotFound: The class does not exist
            SessionNotFound: It is someone else's personal training (sfv-19)
            SessionCancelled: The class was cancelled (#11)
            BookingClosed: The class has started or ended (#10)
            AlreadyBooked: The client already booked this class (#8)
            OverlappingBooking: The client has another class at that time (#12)
            NoActivePass: The client has no valid pass (#4)
            PassDoesNotCoverDate: The pass is not valid on the class day (#5)
            NoEntriesLeft: The quantity pass has no entries left (#6)
            NoFreeSpots: The class is full (#7, #14)
        """
        if user.role != Role.CLIENT:
            raise Forbidden()
        session = self.get_visible_session(session_id, user)
        current = now()
        if session.is_cancelled:
            raise SessionCancelled()
        if session.starts_at <= current:
            raise BookingClosed()
        if self._booked_session_ids(user.id, [session.id]):
            raise AlreadyBooked()
        if self._has_overlapping_booking(user.id, session):
            raise OverlappingBooking()

        passes = PassService(self.db)
        class_date = session.starts_at.date()
        passes.check_pass(user.id, class_date)

        try:
            # BR-01: take a spot only if one is free, in a single statement.
            result = self.db.execute(
                update(ClassSession)
                .where(
                    ClassSession.id == session.id,
                    ClassSession.cancelled_at.is_(None),
                    ClassSession.booked < ClassSession.capacity,
                )
                .values(booked=ClassSession.booked + 1)
                .execution_options(synchronize_session=False)
            )
            if _rowcount(result) != 1:
                self.db.refresh(session)
                raise SessionCancelled() if session.is_cancelled else NoFreeSpots()

            reservation = Reservation(class_session_id=session.id, user_id=user.id)
            self.db.add(reservation)
            try:
                self.db.flush()
            except IntegrityError:
                # BR-02: the same client booked in a parallel request.
                raise AlreadyBooked() from None
            passes.consume_entry(user.id, class_date, reservation.id)
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

        self.db.refresh(reservation)
        warning = (
            None if client_can_cancel(reservation, current) else LATE_BOOKING_WARNING
        )
        return reservation, warning

    def _has_overlapping_booking(self, user_id: int, session: ClassSession) -> bool:
        """BR-06: another active reservation for a class at the same time."""
        return self._exists(
            select(Reservation.id)
            .join(ClassSession, Reservation.class_session_id == ClassSession.id)
            .where(
                Reservation.user_id == user_id,
                Reservation.status == ReservationStatus.ACTIVE,
                ClassSession.id != session.id,
                ClassSession.cancelled_at.is_(None),
                ClassSession.starts_at < session.ends_at,
                ClassSession.ends_at > session.starts_at,
            )
        )

    # --- Cancelling a reservation (US-02-03) -----------------------------------

    def cancel_reservation(
        self, user: UserSchema, reservation_id: int, refund_exception: bool = False
    ) -> tuple[Reservation, bool]:
        """
        Cancels a reservation and frees the spot. A client may cancel their own
        up to 12 h before the class, and the entry comes back. An admin may cancel
        anyone's until the class starts (Z5); below 12 h the entry comes back only
        when the admin marks an exception (PO decision sfv-15).

        Args:
            user (UserSchema): Who cancels: the client or an admin
            reservation_id (int): The reservation to cancel
            refund_exception (bool): Admin only: return the entry also below 12 h

        Returns:
            tuple[Reservation, bool]: The reservation, and whether the entry was
                returned to the pass

        Raises:
            ReservationNotFound: The reservation does not exist
            Forbidden: A client tries to cancel someone else's reservation (#6)
            ReservationNotActive: It is already cancelled or the class was (#5)
            ClassAlreadyStarted: The class has started or ended (#4)
            TooLateToCancel: A client cancels less than 12 h before (#3)
        """
        reservation = self.db.get(Reservation, reservation_id)
        if reservation is None:
            raise ReservationNotFound()
        if reservation.user_id != user.id and not user.is_admin:
            raise Forbidden()
        if reservation.status != ReservationStatus.ACTIVE:
            raise ReservationNotActive()
        current = now()
        session = reservation.class_session
        if session.starts_at <= current:
            raise ClassAlreadyStarted()
        in_time = client_can_cancel(reservation, current)
        if not user.is_admin and not in_time:
            raise TooLateToCancel()
        refund = in_time or (user.is_admin and refund_exception)

        try:
            result = self.db.execute(
                update(Reservation)
                .where(
                    Reservation.id == reservation.id,
                    Reservation.status == ReservationStatus.ACTIVE,
                )
                .values(
                    status=ReservationStatus.CANCELLED,
                    cancelled_at=datetime.now(UTC),
                    cancelled_by_id=user.id,
                )
                .execution_options(synchronize_session=False)
            )
            if _rowcount(result) != 1:
                raise ReservationNotActive()
            self.db.execute(
                update(ClassSession)
                .where(ClassSession.id == session.id, ClassSession.booked > 0)
                .values(booked=ClassSession.booked - 1)
                .execution_options(synchronize_session=False)
            )
            if refund:
                PassService(self.db).refund_entry(reservation.id)
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise
        self.db.refresh(reservation)
        self.db.refresh(session)
        return reservation, refund

    # --- My reservations (US-02-04) --------------------------------------------

    def list_reservations(self, user_id: int) -> list[Reservation]:
        """All reservations of a client, by class start time."""
        return list(
            self.db.execute(
                select(Reservation)
                .join(ClassSession, Reservation.class_session_id == ClassSession.id)
                .where(Reservation.user_id == user_id)
                .order_by(ClassSession.starts_at, Reservation.id)
            ).scalars()
        )

    # --- Participants (US-02-07) -----------------------------------------------

    def list_participants(
        self, user: UserSchema, session_id: int
    ) -> tuple[ClassSession, list[Reservation]]:
        """
        Active reservations of a class, by participant name.

        Raises:
            Forbidden: The user is a client, or a trainer of another class (#4, #6)
            SessionNotFound: The class does not exist
        """
        if user.role not in (Role.ADMIN, Role.TRAINER):
            raise Forbidden()
        session = self.get_session(session_id)
        if user.role == Role.TRAINER and session.trainer_id != user.id:
            raise Forbidden()
        reservations = list(
            self.db.execute(
                select(Reservation)
                .join(User, Reservation.user_id == User.id)
                .where(
                    Reservation.class_session_id == session.id,
                    Reservation.status == ReservationStatus.ACTIVE,
                )
                .order_by(User.last_name, User.first_name, User.id)
            ).scalars()
        )
        return session, reservations
