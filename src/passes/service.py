from datetime import UTC, date, datetime, timedelta
from typing import cast
from zoneinfo import ZoneInfo

from sqlalchemy import CursorResult, select, update
from sqlalchemy.orm import Session

from auth.schema import Role, User
from config import settings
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
from passes.models import (
    ClientPassRead,
    PassAssign,
    PassStatus,
    PassTopUpRead,
    PassTypeRead,
)
from passes.schema import ClientPass, PassKind, PassTopUp, PassType, PassUsage

# Offer loaded on startup when the pass_types table is empty (Z7).
DEFAULT_PASS_TYPES: list[dict] = [
    {"name": "4 wejścia", "kind": PassKind.QUANTITY, "entries": 4, "duration_days": 30},
    {"name": "8 wejść", "kind": PassKind.QUANTITY, "entries": 8, "duration_days": 30},
    {"name": "12 wejść", "kind": PassKind.QUANTITY, "entries": 12, "duration_days": 60},
    {"name": "Miesięczny", "kind": PassKind.TIME, "entries": None, "duration_days": 30},
    {"name": "Kwartalny", "kind": PassKind.TIME, "entries": None, "duration_days": 90},
]


def today() -> date:
    """Current date in the studio's timezone."""
    return datetime.now(ZoneInfo(settings.TIMEZONE)).date()


def _is_unlimited(client_pass: ClientPass) -> bool:
    return client_pass.entries_left is None


def _has_entries(client_pass: ClientPass) -> bool:
    return _is_unlimited(client_pass) or (client_pass.entries_left or 0) > 0


def pass_status(client_pass: ClientPass, on: date) -> PassStatus:
    if client_pass.end_date < on:
        return PassStatus.EXPIRED
    if not _has_entries(client_pass):
        return PassStatus.EXHAUSTED
    if client_pass.start_date > on:
        return PassStatus.UPCOMING
    return PassStatus.ACTIVE


def pass_type_read(pass_type: PassType) -> PassTypeRead:
    return PassTypeRead(
        id=pass_type.id,
        name=pass_type.name,
        kind=pass_type.kind,
        entries=pass_type.entries,
        duration_days=pass_type.duration_days,
        unlimited=pass_type.kind == PassKind.TIME,
    )


def top_up_read(top_up: PassTopUp) -> PassTopUpRead:
    price = top_up.price_per_entry
    return PassTopUpRead(
        id=top_up.id,
        client_pass_id=top_up.client_pass_id,
        entries=top_up.entries,
        price_per_entry=price,
        total_price=None if price is None else price * top_up.entries,
        created_at=top_up.created_at,
    )


def client_pass_read(client_pass: ClientPass, on: date | None = None) -> ClientPassRead:
    return ClientPassRead(
        id=client_pass.id,
        user_id=client_pass.user_id,
        pass_type=pass_type_read(client_pass.pass_type),
        start_date=client_pass.start_date,
        end_date=client_pass.end_date,
        entries_total=client_pass.entries_total,
        entries_left=client_pass.entries_left,
        unlimited=_is_unlimited(client_pass),
        status=pass_status(client_pass, on or today()),
        created_at=client_pass.created_at,
    )


class PassService:
    """
    Service handling pass types, client passes and entry accounting (SFV-4).

    Admin-facing methods (assign_pass, seed_pass_types) commit on their own.
    Methods meant for the reservation system (consume_entry, refund_entry,
    refund_entries) only flush: the caller owns the transaction, so a reservation
    and its entry charge are committed or rolled back together (US-01-07 #3).
    """

    def __init__(self, db: Session):
        self.db: Session = db

    # --- Pass types (US-01-03) -------------------------------------------------

    def seed_pass_types(self) -> None:
        if self.db.execute(select(PassType.id).limit(1)).first() is not None:
            return
        self.db.add_all(PassType(**data) for data in DEFAULT_PASS_TYPES)
        self.db.commit()

    def list_pass_types(self) -> list[PassType]:
        """Pass types currently in the offer; unavailable ones are hidden."""
        return list(
            self.db.execute(
                select(PassType)
                .where(PassType.is_active.is_(True))
                .order_by(PassType.id)
            ).scalars()
        )

    # --- Clients ---------------------------------------------------------------

    def list_clients(self) -> list[User]:
        return list(
            self.db.execute(
                select(User)
                .where(User.role == Role.CLIENT)
                .order_by(User.last_name, User.first_name, User.id)
            ).scalars()
        )

    def get_client(self, user_id: int) -> User:
        user = self.db.get(User, user_id)
        if user is None or user.role != Role.CLIENT:
            raise ClientNotFound()
        return user

    # --- Client passes (US-01-04, US-01-05) ------------------------------------

    def list_client_passes(self, user_id: int) -> list[ClientPass]:
        """All passes of a client, newest first."""
        return list(
            self.db.execute(
                select(ClientPass)
                .where(ClientPass.user_id == user_id)
                .order_by(ClientPass.start_date.desc(), ClientPass.id.desc())
            ).scalars()
        )

    def _overlapping_pass(
        self, user_id: int, start: date, end: date, exclude_id: int | None = None
    ) -> ClientPass | None:
        """
        A pass that prevents another one in [start, end] (BR-01-03, PO decision
        sfv-10: one pass per billing period): not expired, still usable and valid
        on at least one of those days. A used-up quantity pass does not count, so
        the reception can sell the next one right away (sfv-6). A pass for a later
        period can be assigned in advance (sfv-7).
        """
        now = today()
        for client_pass in self.list_client_passes(user_id):
            if (
                client_pass.id != exclude_id
                and client_pass.end_date >= now
                and _has_entries(client_pass)
                and client_pass.start_date <= end
                and client_pass.end_date >= start
            ):
                return client_pass
        return None

    def assign_pass(
        self, user_id: int, data: PassAssign, assigned_by_id: int | None = None
    ) -> ClientPass:
        """
        Assigns a pass to a client, also in advance for a later period.

        Args:
            user_id (int): The client
            data (PassAssign): Pass type and validity period
            assigned_by_id (int | None): The admin who assigns it

        Returns:
            ClientPass: The new pass

        Raises:
            ClientNotFound: The user does not exist or is not a client.
            PassTypeNotFound: The pass type does not exist or is not offered.
            InvalidValidityPeriod: The end date is before the start date or today.
            ActivePassExists: Another usable pass is valid on some day of the period.
        """
        self.get_client(user_id)

        pass_type = self.db.get(PassType, data.pass_type_id)
        if pass_type is None or not pass_type.is_active:
            raise PassTypeNotFound()

        end_date = data.end_date or data.start_date + timedelta(
            days=pass_type.duration_days - 1
        )
        # A pass that ended before today would be expired on arrival.
        if end_date < data.start_date or end_date < today():
            raise InvalidValidityPeriod()

        if self._overlapping_pass(user_id, data.start_date, end_date) is not None:
            raise ActivePassExists()

        client_pass = ClientPass(
            user_id=user_id,
            pass_type_id=pass_type.id,
            start_date=data.start_date,
            end_date=end_date,
            entries_total=pass_type.entries,
            entries_left=pass_type.entries,
            assigned_by_id=assigned_by_id,
        )
        self.db.add(client_pass)
        self.db.commit()
        self.db.refresh(client_pass)
        return client_pass

    # --- Extra entries (US-01-08, PO decision sfv-7) ---------------------------

    def top_up(
        self, user_id: int, pass_id: int, entries: int, added_by_id: int | None = None
    ) -> PassTopUp:
        """
        Adds extra entries to a client's used-up quantity pass, at the price set in
        EXTRA_ENTRY_PRICE. The reception takes the payment; nothing is paid online.

        Args:
            user_id (int): The client
            pass_id (int): The client's pass
            entries (int): How many entries to add
            added_by_id (int | None): The admin who adds them

        Returns:
            PassTopUp: The record of the top-up, with its price

        Raises:
            ClientNotFound: The user does not exist or is not a client.
            ClientPassNotFound: The pass does not exist or is someone else's.
            TopUpRefused: The pass is a time pass.
            TopUpRefused: The pass has expired.
            TopUpRefused: The pass still has entries left.
            ActivePassExists: Another usable pass covers the same days.
        """
        self.get_client(user_id)
        client_pass = self.db.get(ClientPass, pass_id)
        if client_pass is None or client_pass.user_id != user_id:
            raise ClientPassNotFound()
        if _is_unlimited(client_pass):
            raise TopUpRefused("Karnet czasowy nie ma limitu wejść")
        if client_pass.end_date < today():
            raise TopUpRefused("Karnet wygasł")
        if _has_entries(client_pass):
            raise TopUpRefused("Karnet ma jeszcze wolne wejścia")
        if (
            self._overlapping_pass(
                user_id, client_pass.start_date, client_pass.end_date, client_pass.id
            )
            is not None
        ):
            raise ActivePassExists()

        try:
            # Only while the pass is still used up, so two clicks add entries once.
            result = cast(
                CursorResult,
                self.db.execute(
                    update(ClientPass)
                    .where(
                        ClientPass.id == client_pass.id, ClientPass.entries_left == 0
                    )
                    .values(
                        entries_left=entries,
                        entries_total=ClientPass.entries_total + entries,
                    )
                    .execution_options(synchronize_session=False)
                ),
            )
            if result.rowcount != 1:
                raise TopUpRefused("Karnet ma jeszcze wolne wejścia")
            top_up = PassTopUp(
                client_pass_id=client_pass.id,
                entries=entries,
                price_per_entry=settings.EXTRA_ENTRY_PRICE,
                added_by_id=added_by_id,
            )
            self.db.add(top_up)
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise
        self.db.refresh(top_up)
        return top_up

    def list_top_ups(self, pass_id: int) -> list[PassTopUp]:
        return list(
            self.db.execute(
                select(PassTopUp)
                .where(PassTopUp.client_pass_id == pass_id)
                .order_by(PassTopUp.id)
            ).scalars()
        )

    def get_current_pass(self, user_id: int) -> ClientPass | None:
        """
        The pass to show to the client in "Mój karnet": the one valid today
        (a usable one first, else a used-up one, so the client sees that entries
        ran out); otherwise the nearest upcoming one; otherwise the most recently
        expired one, so the client sees it marked as expired. None when the
        client never had a pass.
        """
        passes = self.list_client_passes(user_id)
        if not passes:
            return None
        now = today()
        by_start = sorted(passes, key=lambda p: (p.start_date, p.id))
        current = [p for p in by_start if p.start_date <= now <= p.end_date]
        if current:
            usable = [p for p in current if _has_entries(p)]
            return (usable or current)[0]
        upcoming = [p for p in by_start if p.start_date > now]
        if upcoming:
            usable = [p for p in upcoming if _has_entries(p)]
            return (usable or upcoming)[0]
        return max(passes, key=lambda p: (p.end_date, p.id))

    # --- Reservation support (US-01-06, US-01-07) ------------------------------

    def check_pass(self, user_id: int, on_date: date) -> ClientPass:
        """
        Checks whether the client's pass allows booking a class on `on_date`
        and returns the pass to charge.

        Raises:
            NoActivePass: The client has no pass that is still valid.
            PassDoesNotCoverDate: The pass is not valid on the class day.
            NoEntriesLeft: The quantity pass covering that day has 0 entries.
        """
        now = today()
        valid = [p for p in self.list_client_passes(user_id) if p.end_date >= now]
        if not valid:
            raise NoActivePass()

        covering = [p for p in valid if p.start_date <= on_date <= p.end_date]
        if not covering:
            raise PassDoesNotCoverDate()

        for client_pass in covering:
            if _has_entries(client_pass):
                return client_pass
        raise NoEntriesLeft()

    def consume_entry(
        self, user_id: int, on_date: date, reservation_id: int
    ) -> PassUsage:
        """
        Charges one entry for a successful reservation (BR-01-06). Time passes
        are recorded but nothing is subtracted.

        Idempotent: if this reservation was already charged, the existing usage
        is returned and nothing is subtracted again (US-01-07 #7).

        Flushes but does not commit; see the class docstring.
        """
        existing = self._usage_for(reservation_id)
        if existing is not None:
            return existing

        client_pass = self.check_pass(user_id, on_date)

        if not _is_unlimited(client_pass):
            # Final check at the moment of use: decrement only if an entry is
            # still free, so two simultaneous bookings cannot overdraw the pass.
            result = cast(
                CursorResult,
                self.db.execute(
                    update(ClientPass)
                    .where(ClientPass.id == client_pass.id, ClientPass.entries_left > 0)
                    .values(entries_left=ClientPass.entries_left - 1)
                    .execution_options(synchronize_session=False)
                ),
            )
            if result.rowcount != 1:
                raise NoEntriesLeft()
            self.db.refresh(client_pass)

        usage = PassUsage(client_pass_id=client_pass.id, reservation_id=reservation_id)
        self.db.add(usage)
        self.db.flush()
        return usage

    def refund_entry(self, reservation_id: int) -> PassUsage | None:
        """
        Returns the entry charged for a reservation after an allowed cancellation
        or a cancelled class (BR-01-07). Whether the cancellation is allowed
        (12 h rule, admin before the start) is decided by SFV-5.

        Idempotent: an entry is returned at most once. Returns None when nothing
        was charged for this reservation.

        Flushes but does not commit; see the class docstring.
        """
        usage = self._usage_for(reservation_id)
        if usage is None or usage.refunded_at is not None:
            return usage

        usage.refunded_at = datetime.now(UTC)
        client_pass = usage.client_pass
        if not _is_unlimited(client_pass):
            self.db.execute(
                update(ClientPass)
                .where(
                    ClientPass.id == client_pass.id,
                    ClientPass.entries_left < ClientPass.entries_total,
                )
                .values(entries_left=ClientPass.entries_left + 1)
                .execution_options(synchronize_session=False)
            )
            self.db.refresh(client_pass)
        self.db.flush()
        return usage

    def refund_entries(self, reservation_ids: list[int]) -> list[PassUsage]:
        """Refunds entries for all reservations of a cancelled class (US-01-07 #6)."""
        refunded = (
            self.refund_entry(reservation_id) for reservation_id in reservation_ids
        )
        return [usage for usage in refunded if usage is not None]

    def _usage_for(self, reservation_id: int) -> PassUsage | None:
        return self.db.execute(
            select(PassUsage).where(PassUsage.reservation_id == reservation_id)
        ).scalar_one_or_none()
