import os
from collections.abc import Callable, Iterator
from datetime import date

import pytest

# Must be set before `config` is imported: it requires JWT_SECRET_KEY and
# creates the engine from DATABASE_URL at import time.
os.environ["JWT_SECRET_KEY"] = "test-secret-key-at-least-32-bytes-long"
os.environ["DATABASE_URL"] = "sqlite://"

import bcrypt
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from auth.models import User, UserRegister
from auth.schema import Role
from auth.service import AuthService
from auth.utils import create_access_token
from common.db.database import Base
from common.db.dependencies import get_db
from main import app
from passes.models import PassAssign
from passes.schema import ClientPass, PassType
from passes.service import PassService

TODAY = date(2026, 12, 6)
# Validity of a pass that is already expired on TODAY.
OCTOBER = {"start": date(2026, 10, 1), "end": date(2026, 10, 31)}
PASSWORD = "secret1"

_gensalt = bcrypt.gensalt


@pytest.fixture(autouse=True)
def fast_hashing(monkeypatch: pytest.MonkeyPatch) -> None:
    """bcrypt's default cost makes every registration slow; tests don't need it."""
    monkeypatch.setattr(bcrypt, "gensalt", lambda: _gensalt(rounds=4))


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch: pytest.MonkeyPatch) -> None:
    """Pass validity depends on "today"; pin it so tests are deterministic."""
    monkeypatch.setattr("passes.service.today", lambda: TODAY)


# --- Database and services ----------------------------------------------------


@pytest.fixture
def session_factory() -> Iterator[sessionmaker[Session]]:
    """A fresh in-memory database per test, shared by all its sessions."""
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, autoflush=False)
    engine.dispose()


@pytest.fixture
def db(session_factory: sessionmaker[Session]) -> Iterator[Session]:
    with session_factory() as session:
        yield session


@pytest.fixture
def auth(db: Session) -> AuthService:
    return AuthService(db)


@pytest.fixture
def passes(db: Session) -> PassService:
    service = PassService(db)
    service.seed_pass_types()
    return service


@pytest.fixture
def types(db: Session, passes: PassService) -> dict[str, PassType]:
    return {t.name: t for t in db.query(PassType)}


# --- Users and passes ---------------------------------------------------------


@pytest.fixture
def register(auth: AuthService) -> Callable[..., User]:
    def _register(email: str, role: Role = Role.CLIENT) -> User:
        return auth.create_user(
            UserRegister(
                username=email,
                password=PASSWORD,
                first_name="Jan",
                last_name="Kowalski",
            ),
            role=role,
        )

    return _register


@pytest.fixture
def client(register: Callable[..., User]) -> User:
    return register("jan@example.com")


@pytest.fixture
def admin(register: Callable[..., User]) -> User:
    return register("admin@example.com", role=Role.ADMIN)


@pytest.fixture
def assign(
    passes: PassService, types: dict[str, PassType], client: User, admin: User
) -> Callable[..., ClientPass]:
    """Assigns a pass by type name; to the default client unless `user_id` is given."""

    def _assign(
        type_name: str,
        start: date = TODAY,
        end: date | None = None,
        user_id: int | None = None,
    ) -> ClientPass:
        return passes.assign_pass(
            user_id or client.id,
            PassAssign(
                pass_type_id=types[type_name].id, start_date=start, end_date=end
            ),
            assigned_by_id=admin.id,
        )

    return _assign


@pytest.fixture
def assign_expired(
    assign: Callable[..., ClientPass], monkeypatch: pytest.MonkeyPatch
) -> Callable[..., ClientPass]:
    """
    Assigns a pass valid in October 2026, which is expired by TODAY. Passes that
    are already expired cannot be assigned, so "today" is moved back to the start
    of October for the assignment.
    """

    def _assign_expired(type_name: str, user_id: int | None = None) -> ClientPass:
        with monkeypatch.context() as m:
            m.setattr("passes.service.today", lambda: OCTOBER["start"])
            return assign(type_name, user_id=user_id, **OCTOBER)

    return _assign_expired


@pytest.fixture
def use_up(passes: PassService, client: User) -> Callable[[int], None]:
    """Consumes `count` entries of the default client's pass, one reservation each."""

    def _use_up(count: int) -> None:
        for reservation_id in range(count):
            passes.consume_entry(client.id, TODAY, reservation_id)

    return _use_up


# --- HTTP ---------------------------------------------------------------------


@pytest.fixture
def api(
    session_factory: sessionmaker[Session], passes: PassService
) -> Iterator[TestClient]:
    """
    HTTP client for the app, backed by the test database (with pass types seeded).
    The lifespan is not run, so the app's own database is never touched.
    """

    def _get_db() -> Iterator[Session]:
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = _get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


def bearer(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


@pytest.fixture
def client_headers(client: User) -> dict[str, str]:
    return bearer(client)


@pytest.fixture
def admin_headers(admin: User) -> dict[str, str]:
    return bearer(admin)
