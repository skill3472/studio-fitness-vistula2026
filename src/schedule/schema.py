import enum
from datetime import UTC, datetime

from sqlalchemy import CheckConstraint, Enum, ForeignKey, Index, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from auth.schema import User
from common.db.database import Base


class ReservationStatus(str, enum.Enum):
    """
    Stored status of a reservation. "Odbyta" (completed) is not stored: it is an
    active reservation whose class has ended (see `ReservationState`).
    """

    ACTIVE = "active"  # "Aktywna"
    CANCELLED = "cancelled"  # "Anulowana": by the client (>= 12 h before) or an admin
    CLASS_CANCELLED = "class_cancelled"  # "Odwołana": the admin cancelled the class


class ClassType(Base):
    """A kind of class, e.g. Joga (Z7: loaded on startup, not managed in v1)."""

    __tablename__ = "class_types"

    id: Mapped[int] = mapped_column(autoincrement=True, primary_key=True)
    name: Mapped[str] = mapped_column(unique=True, nullable=False)


class Room(Base):
    """A room of the studio (Z7: loaded on startup, not managed in v1)."""

    __tablename__ = "rooms"

    id: Mapped[int] = mapped_column(autoincrement=True, primary_key=True)
    name: Mapped[str] = mapped_column(unique=True, nullable=False)


class ClassSession(Base):
    """
    A class in the schedule ("termin zajęć"): type, time, trainer, room and capacity.

    Times are the studio's wall-clock time (settings.TIMEZONE), without a timezone.
    """

    __tablename__ = "class_sessions"
    __table_args__ = (
        CheckConstraint("ends_at > starts_at", name="period"),
        CheckConstraint("capacity >= 1", name="capacity_positive"),
        # BR-01, BR-09: the database itself refuses overbooking.
        CheckConstraint("booked >= 0 AND booked <= capacity", name="booked"),
    )

    id: Mapped[int] = mapped_column(autoincrement=True, primary_key=True)
    class_type_id: Mapped[int] = mapped_column(
        ForeignKey("class_types.id"), nullable=False
    )
    trainer_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), index=True, nullable=False
    )
    room_id: Mapped[int] = mapped_column(ForeignKey("rooms.id"), nullable=False)
    # Set for a personal training (PO decision sfv-19): only this client sees the
    # class in the schedule and can book it. NULL: a class open to everyone.
    client_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), index=True, nullable=True
    )
    starts_at: Mapped[datetime] = mapped_column(index=True, nullable=False)
    ends_at: Mapped[datetime] = mapped_column(nullable=False)
    capacity: Mapped[int] = mapped_column(nullable=False)
    # Number of active reservations. Kept next to `capacity` so that taking a spot
    # is one conditional UPDATE (`booked < capacity`): two people booking the last
    # spot at the same time cannot both get it (US-02-02 #14).
    booked: Mapped[int] = mapped_column(default=0, nullable=False)
    cancelled_at: Mapped[datetime | None] = mapped_column(nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(UTC), nullable=False
    )

    class_type: Mapped[ClassType] = relationship(lazy="joined")
    trainer: Mapped[User] = relationship(lazy="joined", foreign_keys=[trainer_id])
    client: Mapped[User | None] = relationship(lazy="joined", foreign_keys=[client_id])
    room: Mapped[Room] = relationship(lazy="joined")

    @property
    def is_personal(self) -> bool:
        return self.client_id is not None

    @property
    def is_cancelled(self) -> bool:
        return self.cancelled_at is not None


class Reservation(Base):
    """
    A client's booking of a class. A new booking after a cancellation is a new row,
    so every reservation is charged and refunded at most once (SFV-4, BR-01-07).
    """

    __tablename__ = "reservations"
    __table_args__ = (
        # BR-02: at most one active reservation per client and class.
        Index(
            "uq_reservations_active_session_user",
            "class_session_id",
            "user_id",
            unique=True,
            sqlite_where=text("status = 'active'"),
            postgresql_where=text("status = 'active'"),
        ),
    )

    id: Mapped[int] = mapped_column(autoincrement=True, primary_key=True)
    class_session_id: Mapped[int] = mapped_column(
        ForeignKey("class_sessions.id"), index=True, nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), index=True, nullable=False
    )
    status: Mapped[ReservationStatus] = mapped_column(
        Enum(ReservationStatus, values_callable=lambda e: [m.value for m in e]),
        default=ReservationStatus.ACTIVE,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(UTC), nullable=False
    )
    cancelled_at: Mapped[datetime | None] = mapped_column(nullable=True)
    # Who cancelled: the client or an admin. NULL when the whole class was cancelled.
    cancelled_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )

    class_session: Mapped[ClassSession] = relationship(lazy="joined")
    user: Mapped[User] = relationship(lazy="joined", foreign_keys=[user_id])
