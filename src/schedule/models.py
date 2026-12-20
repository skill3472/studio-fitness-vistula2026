import datetime as dt
import enum
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field
from pydantic_core import PydanticCustomError


class ReservationState(str, enum.Enum):
    """Status shown to users: the stored status, plus the computed "Odbyta"."""

    ACTIVE = "active"  # "Aktywna"
    CANCELLED = "cancelled"  # "Anulowana"
    CLASS_CANCELLED = "class_cancelled"  # "Odwołana"
    COMPLETED = "completed"  # "Odbyta": active and the class has ended


def _validate_capacity(value: int) -> int:
    if value < 1:
        raise PydanticCustomError(
            "value_error", "Limit miejsc musi wynosić co najmniej 1"
        )
    return value


Capacity = Annotated[int, AfterValidator(_validate_capacity)]


# --- Dictionaries (Z7) ------------------------------------------------------------


class ClassTypeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class RoomRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class TrainerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str


class TrainerGrant(BaseModel):
    """The client who gets the trainer role (US-02-08, SFV-62)."""

    user_id: int


class SessionClientRead(BaseModel):
    """The client a personal training is for (sfv-19)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str


# --- Classes in the schedule --------------------------------------------------------


class SessionCreate(BaseModel):
    """A new class in the schedule (US-02-05). Times are the studio's local time."""

    class_type_id: int
    trainer_id: int
    room_id: int
    date: dt.date
    start_time: dt.time
    end_time: dt.time
    capacity: Capacity
    client_id: int | None = Field(
        default=None,
        description="Personal training: the only client who sees and can book it (capacity 1).",
    )


class SessionUpdate(BaseModel):
    """
    Changes to a class (US-02-05). Fields left out (or null) stay as they are,
    except `client_id`: an explicit null turns a personal training into an open class.
    """

    class_type_id: int | None = None
    trainer_id: int | None = None
    room_id: int | None = None
    date: dt.date | None = None
    start_time: dt.time | None = None
    end_time: dt.time | None = None
    capacity: Capacity | None = None
    client_id: int | None = None


class SessionRead(BaseModel):
    id: int
    class_type: ClassTypeRead
    trainer: TrainerRead
    room: RoomRead
    starts_at: dt.datetime = Field(description="With the studio's UTC offset.")
    ends_at: dt.datetime = Field(description="With the studio's UTC offset.")
    capacity: int
    client: SessionClientRead | None = Field(
        default=None,
        description="Set for a personal training; only that client sees it (sfv-19).",
    )
    booked: int = Field(description="Number of active reservations.")
    free: int = Field(description="Free spots; 0 for a cancelled class.")
    cancelled: bool
    booked_by_me: bool | None = Field(
        default=None,
        description="Whether the logged-in user has an active reservation; null for guests.",
    )


# --- Reservations ----------------------------------------------------------------


class ReservationRead(BaseModel):
    id: int
    status: ReservationState
    session: SessionRead
    created_at: dt.datetime
    cancelled_at: dt.datetime | None
    cancellable: bool = Field(
        description="Whether the client can still cancel it (active, >= 12 h before the class)."
    )


class ReservationCancel(BaseModel):
    """Options for cancelling a reservation (US-02-03)."""

    refund_exception: bool = Field(
        default=False,
        description=(
            "Admin only: return the entry although the class starts in less than "
            "12 h (PO decision sfv-15). Ignored for clients."
        ),
    )


class CancelledReservationRead(ReservationRead):
    entry_returned: bool = Field(
        description="Whether the entry went back to the client's pass."
    )


class BookingRead(ReservationRead):
    warning: str | None = Field(
        default=None,
        description="Set when booking less than 12 h before the class (US-02-02 #13).",
    )


class ParticipantRead(BaseModel):
    reservation_id: int
    user_id: int
    first_name: str
    last_name: str


class ParticipantList(BaseModel):
    """US-02-07: who has an active reservation, e.g. "Zapisanych: 8 z 12"."""

    session: SessionRead
    participants: list[ParticipantRead]
