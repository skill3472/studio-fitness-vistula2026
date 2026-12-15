import enum
from datetime import UTC, datetime

from sqlalchemy import Enum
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
