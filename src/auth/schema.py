import enum
from datetime import UTC, datetime

from sqlalchemy import Enum, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from common.db.database import Base


class Role(str, enum.Enum):
    CLIENT = "client"
    ADMIN = "admin"
    TRAINER = "trainer"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(autoincrement=True, primary_key=True)
    # The login name is the user's e-mail address (BR-01-01: one account per e-mail).
    username: Mapped[str] = mapped_column(index=True, unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(nullable=False)
    first_name: Mapped[str] = mapped_column(nullable=False)
    last_name: Mapped[str] = mapped_column(nullable=False)
    role: Mapped[Role] = mapped_column(
        Enum(Role, values_callable=lambda e: [m.value for m in e]),
        default=Role.CLIENT,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(UTC), nullable=False
    )


class PasswordResetCode(Base):
    """
    A one-time code e-mailed to a user who forgot their password (PO decision
    sfv-23). Only a hash of the code is stored. A new request makes the older
    codes of that user unusable.
    """

    __tablename__ = "password_reset_codes"

    id: Mapped[int] = mapped_column(autoincrement=True, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), index=True, nullable=False
    )
    code_hash: Mapped[str] = mapped_column(nullable=False)
    # Naive UTC, like the other timestamps.
    expires_at: Mapped[datetime] = mapped_column(nullable=False)
    # Wrong guesses so far; the code stops working at PASSWORD_RESET_MAX_ATTEMPTS.
    attempts: Mapped[int] = mapped_column(default=0, nullable=False)
    # Set when the password was changed with it, or a newer code replaced it.
    used_at: Mapped[datetime | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(UTC), nullable=False
    )
