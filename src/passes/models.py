import enum
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from passes.schema import PassKind


class PassStatus(str, enum.Enum):
    ACTIVE = "active"  # valid today and usable
    UPCOMING = "upcoming"  # starts in the future
    EXHAUSTED = "exhausted"  # quantity pass with 0 entries left
    EXPIRED = "expired"  # end date has passed ("Wygasły")


class PassTypeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    kind: PassKind
    entries: int | None = Field(description="Number of entries; null for time passes.")
    duration_days: int
    unlimited: bool = Field(description="True for time passes (no entry limit).")


class PassAssign(BaseModel):
    """Admin's request to assign a pass to a client (US-01-04)."""

    pass_type_id: int
    start_date: date
    end_date: date | None = Field(
        default=None,
        description="Last valid day. Defaults to start_date + the type's duration - 1.",
    )


class PassTopUpCreate(BaseModel):
    """Admin's request to add extra entries to a used-up pass (US-01-08)."""

    entries: int = Field(ge=1, le=100)


class PassTopUpRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    client_pass_id: int
    entries: int
    price_per_entry: Decimal | None
    total_price: Decimal | None = Field(description="entries * price_per_entry")
    created_at: datetime


class ExtraEntryPrice(BaseModel):
    """Price of one extra entry (US-01-08); null when the studio has not set it."""

    price: Decimal | None


class ClientPassRead(BaseModel):
    id: int
    user_id: int
    pass_type: PassTypeRead
    start_date: date
    end_date: date
    entries_total: int | None
    entries_left: int | None
    unlimited: bool
    status: PassStatus
    created_at: datetime


class PassCheckResult(BaseModel):
    """Result of checking whether a pass allows booking on a given day (US-01-06)."""

    allowed: bool
    reason: str | None = None
    pass_: ClientPassRead | None = Field(default=None, alias="pass")

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)


class PassUsageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    client_pass_id: int
    reservation_id: int
    consumed_at: datetime
    refunded_at: datetime | None
