import hmac
import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from auth.exceptions import (
    ForbiddenError,
    InvalidCredentials,
    InvalidResetCode,
    UserAlreadyExists,
    UserNotFoundError,
)
from auth.models import Token, UserLogin, UserRegister
from auth.models import User as UserSchema
from auth.schema import PasswordResetCode, Role, User
from auth.utils import (
    create_access_token,
    hash_password,
    resolve_user_id_from_token,
    verify_password,
)
from common.mail import Mail
from config import settings

RESET_CODE_DIGITS = 6
# A second request within this time does not send another e-mail.
RESET_CODE_RESEND_AFTER = timedelta(minutes=1)


def utcnow() -> datetime:
    """Current UTC time without tzinfo, as timestamps are stored."""
    return datetime.now(UTC).replace(tzinfo=None)


def _hash_code(code: str) -> str:
    return hmac.new(
        settings.JWT_SECRET_KEY.encode(), code.encode(), "sha256"
    ).hexdigest()


def password_reset_mail(user: User, code: str) -> Mail:
    minutes = settings.PASSWORD_RESET_CODE_MINUTES
    body = (
        f"Dzień dobry {user.first_name},\n\n"
        f"Twój kod do ustawienia nowego hasła: {code}\n\n"
        f"Wpisz go na stronie studia. Kod jest ważny przez {minutes} minut "
        "i działa tylko raz.\n\n"
        "Jeśli to nie Ty prosisz o zmianę hasła, zignoruj tę wiadomość. "
        "Twoje obecne hasło nadal działa.\n\n"
        "Studio Fitness Vistula"
    )
    return Mail(to=user.username, subject="Kod do zmiany hasła", body=body)


class AuthService:
    """Service handling authentication."""

    def __init__(self, db: Session):
        self.db: Session = db

    def create_user(self, schema: UserRegister, role: Role = Role.CLIENT) -> UserSchema:
        """
        Creates a new user in the database or raises if already exists.

        Args:
            schema (UserRegister): E-mail, password and name of the user to register
            role (Role): Role of the new account, a client by default

        Returns:
            UserSchema: Schema of created user

        Raises:
            UserAlreadyExists: When user with provided e-mail already exists (BR-01-01).
        """
        existing = self.db.execute(
            select(User).where(User.username == schema.username)
        ).scalar_one_or_none()
        if existing:
            raise UserAlreadyExists("Konto z tym e-mailem już istnieje")

        user: User = User(
            username=schema.username,
            password_hash=hash_password(schema.password),
            first_name=schema.first_name,
            last_name=schema.last_name,
            role=role,
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return UserSchema.model_validate(user)

    def login(self, schema: UserLogin) -> Token:
        user: User | None = self.db.execute(
            select(User).where(User.username == schema.username.strip().lower())
        ).scalar_one_or_none()
        if user is None or not verify_password(schema.password, user.password_hash):
            raise InvalidCredentials("Incorrect name or password.")

        return Token(access_token=create_access_token(user.id))

    def get_current_user(self, token: str) -> UserSchema:
        user_id: int = resolve_user_id_from_token(token)

        user: User | None = self.db.get(User, user_id)
        if user is None:
            raise InvalidCredentials("Could not validate credentials.")

        return UserSchema.model_validate(user)

    def get_user_by_id(self, id: int) -> UserSchema:
        user: User | None = self.db.get(User, id)
        if user is None:
            raise UserNotFoundError("User with provided ID was not found.")

        return UserSchema.model_validate(user)

    def get_user_for(self, requester: UserSchema, id: int) -> UserSchema:
        """
        Returns a user's data if the requester may see it: their own account,
        or any account when the requester is an admin (US-01-02).

        Raises:
            ForbiddenError: When a client asks for another person's data.
            UserNotFoundError: When an admin asks for a user that does not exist.
        """
        if requester.id != id and not requester.is_admin:
            raise ForbiddenError("Brak uprawnień")
        return self.get_user_by_id(id)

    # --- Password recovery (US-01-09, PO decision sfv-23) ----------------------

    def request_password_reset(self, email: str) -> Mail | None:
        """
        Creates a reset code for the account with this e-mail and returns the
        message to send.

        Args:
            email (str): The e-mail given in the form, already normalised

        Returns:
            Mail | None: The e-mail with the code; None when there is no such
                account, or a code was sent less than a minute ago

        Notes:
            - The caller answers the same way in every case, so the form does not
              reveal which e-mails have an account.
            - A new code makes the user's earlier codes unusable.
        """
        user = self.db.execute(
            select(User).where(User.username == email)
        ).scalar_one_or_none()
        if user is None:
            return None

        now = utcnow()
        latest = self.db.execute(
            select(PasswordResetCode)
            .where(PasswordResetCode.user_id == user.id)
            .order_by(PasswordResetCode.id.desc())
            .limit(1)
        ).scalar_one_or_none()
        if (
            latest is not None
            and latest.used_at is None
            and latest.created_at.replace(tzinfo=None) > now - RESET_CODE_RESEND_AFTER
        ):
            return None

        self.db.execute(
            update(PasswordResetCode)
            .where(
                PasswordResetCode.user_id == user.id,
                PasswordResetCode.used_at.is_(None),
            )
            .values(used_at=now)
        )
        code = f"{secrets.randbelow(10**RESET_CODE_DIGITS):0{RESET_CODE_DIGITS}d}"
        self.db.add(
            PasswordResetCode(
                user_id=user.id,
                code_hash=_hash_code(code),
                expires_at=now
                + timedelta(minutes=settings.PASSWORD_RESET_CODE_MINUTES),
                created_at=now,
            )
        )
        self.db.commit()
        return password_reset_mail(user, code)

    def _valid_reset_code(self, email: str, code: str) -> PasswordResetCode:
        """
        The user's current reset code, if `code` matches it. A wrong guess counts
        as an attempt and is committed even though the call fails.

        Raises:
            InvalidResetCode: No such account, no usable code, or a wrong code
        """
        user = self.db.execute(
            select(User).where(User.username == email)
        ).scalar_one_or_none()
        if user is None:
            raise InvalidResetCode()
        reset = self.db.execute(
            select(PasswordResetCode)
            .where(
                PasswordResetCode.user_id == user.id,
                PasswordResetCode.used_at.is_(None),
            )
            .order_by(PasswordResetCode.id.desc())
            .limit(1)
        ).scalar_one_or_none()
        if (
            reset is None
            or reset.expires_at <= utcnow()
            or reset.attempts >= settings.PASSWORD_RESET_MAX_ATTEMPTS
        ):
            raise InvalidResetCode()
        if not hmac.compare_digest(reset.code_hash, _hash_code(code)):
            reset.attempts += 1
            self.db.commit()
            raise InvalidResetCode()
        return reset

    def verify_reset_code(self, email: str, code: str) -> None:
        """
        Checks the code before the form asks for a new password.

        Raises:
            InvalidResetCode: The code is wrong, expired, used or tried too often
        """
        self._valid_reset_code(email, code)

    def reset_password(self, email: str, code: str, password: str) -> None:
        """
        Sets a new password and uses up the code.

        Raises:
            InvalidResetCode: The code is wrong, expired, used or tried too often
        """
        reset = self._valid_reset_code(email, code)
        user = self.db.get(User, reset.user_id)
        assert user is not None
        user.password_hash = hash_password(password)
        reset.used_at = utcnow()
        self.db.commit()

    def ensure_trainer(
        self, email: str, password: str, first_name: str, last_name: str
    ) -> None:
        """
        Creates a trainer account if no user has this e-mail yet (Z7).

        Notes:
            - An existing account is left as it is, so a restart never changes
              passwords or turns a client with passes into a trainer.
        """
        email = email.strip().lower()
        existing = self.db.execute(
            select(User).where(User.username == email)
        ).scalar_one_or_none()
        if existing is not None:
            return

        self.db.add(
            User(
                username=email,
                password_hash=hash_password(password),
                first_name=first_name,
                last_name=last_name,
                role=Role.TRAINER,
            )
        )
        self.db.commit()

    def ensure_admin(self, email: str, password: str) -> None:
        """Creates the initial admin account if no user has this e-mail yet."""
        email = email.strip().lower()
        existing = self.db.execute(
            select(User).where(User.username == email)
        ).scalar_one_or_none()
        if existing is not None:
            if existing.role != Role.ADMIN:
                existing.role = Role.ADMIN
                self.db.commit()
            return

        self.db.add(
            User(
                username=email,
                password_hash=hash_password(password),
                first_name="Admin",
                last_name="Recepcja",
                role=Role.ADMIN,
            )
        )
        self.db.commit()
