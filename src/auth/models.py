import re
from datetime import datetime
from typing import Annotated, Any, LiteralString

from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints
from pydantic_core import PydanticCustomError

from auth.schema import Role

EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
MAX_PASSWORD_BYTES = 72  # bcrypt limit
MIN_PASSWORD_LENGTH = 6


def _invalid(template: LiteralString, **context: Any) -> PydanticCustomError:
    """
    A validation error whose `msg` is exactly the template filled with `context`.
    A plain ValueError would be reported as "Value error, <message>".
    """
    return PydanticCustomError("value_error", template, context)


def _validate_email(value: str) -> str:
    value = value.strip().lower()
    if not EMAIL_PATTERN.match(value):
        raise _invalid("Niepoprawny e-mail")
    return value


def _validate_password(value: str) -> str:
    if len(value) < MIN_PASSWORD_LENGTH:
        raise _invalid(
            "Hasło musi mieć co najmniej {min} znaków", min=MIN_PASSWORD_LENGTH
        )
    if len(value.encode()) > MAX_PASSWORD_BYTES:
        raise _invalid("Hasło może mieć najwyżej {max} bajty", max=MAX_PASSWORD_BYTES)
    return value


Email = Annotated[str, AfterValidator(_validate_email)]
Password = Annotated[str, AfterValidator(_validate_password)]
Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]


class UserBase(BaseModel):
    username: str
    password_hash: str
    first_name: str
    last_name: str
    role: Role
    created_at: datetime


class UserCreate(UserBase):
    pass


class User(UserBase):
    id: int

    model_config = ConfigDict(from_attributes=True)

    @property
    def is_admin(self) -> bool:
        return self.role == Role.ADMIN

    @property
    def is_client(self) -> bool:
        return self.role == Role.CLIENT


class UserRegister(BaseModel):
    """Registration payload. `username` is the user's e-mail address."""

    username: Email
    password: Password
    first_name: Name
    last_name: Name


class UserLogin(BaseModel):
    username: str
    password: str


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    first_name: str
    last_name: str
    role: Role
    created_at: datetime


ResetCode = Annotated[str, StringConstraints(strip_whitespace=True, max_length=32)]


class PasswordResetRequest(BaseModel):
    """Step 1 of password recovery (US-01-09): where to send the code."""

    email: Email


class PasswordResetVerify(BaseModel):
    """Step 2: the code from the e-mail, checked before the new password is asked."""

    email: Email
    code: ResetCode


class PasswordResetConfirm(PasswordResetVerify):
    """Step 3: the new password, sent with the same code."""

    password: Password


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
