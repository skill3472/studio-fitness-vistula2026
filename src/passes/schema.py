import enum
from datetime import UTC, date, datetime

from sqlalchemy import CheckConstraint, Enum, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from common.db.database import Base


class PassKind(str, enum.Enum):
    QUANTITY = "quantity"  # fixed number of entries (e.g. 8 entries)
    TIME = "time"  # unlimited entries within the validity period (e.g. 30 days)


class PassType(Base):
    """A kind of pass offered by the studio (US-01-03). Seeded on startup (Z7)."""

    __tablename__ = "pass_types"
    __table_args__ = (
        CheckConstraint(
            "(kind = 'quantity' AND entries > 0) OR (kind = 'time' AND entries IS NULL)",
            name="ck_pass_types_entries_match_kind",
        ),
        CheckConstraint("duration_days > 0", name="ck_pass_types_duration_positive"),
    )

    id: Mapped[int] = mapped_column(autoincrement=True, primary_key=True)
    name: Mapped[str] = mapped_column(unique=True, nullable=False)
    kind: Mapped[PassKind] = mapped_column(
        Enum(PassKind, values_callable=lambda e: [m.value for m in e]), nullable=False
    )
    # Number of entries; only for quantity passes.
    entries: Mapped[int | None] = mapped_column(nullable=True)
    # Default validity length, used when the admin does not give an end date.
    duration_days: Mapped[int] = mapped_column(nullable=False)
    # Unavailable types are hidden from the offer and cannot be assigned.
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)


class ClientPass(Base):
    """A pass type assigned to a specific client by an admin (US-01-04)."""

    __tablename__ = "client_passes"
    __table_args__ = (
        CheckConstraint("end_date >= start_date", name="ck_client_passes_period"),
        CheckConstraint(
            "entries_left IS NULL OR (entries_left >= 0 AND entries_left <= entries_total)",
            name="ck_client_passes_entries_left",
        ),
    )

    id: Mapped[int] = mapped_column(autoincrement=True, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), index=True, nullable=False
    )
    pass_type_id: Mapped[int] = mapped_column(
        ForeignKey("pass_types.id"), nullable=False
    )
    start_date: Mapped[date] = mapped_column(nullable=False)
    end_date: Mapped[date] = mapped_column(nullable=False)
    # Snapshot of the type at assignment time; NULL for time passes.
    entries_total: Mapped[int | None] = mapped_column(nullable=True)
    entries_left: Mapped[int | None] = mapped_column(nullable=True)

    assigned_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(UTC), nullable=False
    )

    pass_type: Mapped[PassType] = relationship(lazy="joined")


class PassUsage(Base):
    """
    Ledger of entries charged for reservations (US-01-07).

    One row per reservation makes consuming and refunding idempotent: repeating a
    request for the same reservation never charges or refunds a second time (BR-01-07).
    Rows are also written for time passes so that the history is complete; for them
    nothing is subtracted or returned.
    """

    __tablename__ = "pass_usages"

    id: Mapped[int] = mapped_column(autoincrement=True, primary_key=True)
    client_pass_id: Mapped[int] = mapped_column(
        ForeignKey("client_passes.id"), index=True, nullable=False
    )
    # Reservation ID from EPIC-02. No FK yet, as the reservations table does not exist.
    reservation_id: Mapped[int] = mapped_column(unique=True, nullable=False)
    consumed_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(UTC), nullable=False
    )
    refunded_at: Mapped[datetime | None] = mapped_column(nullable=True)

    client_pass: Mapped[ClientPass] = relationship(lazy="joined")
