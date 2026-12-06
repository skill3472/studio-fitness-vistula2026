from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from sqlalchemy import MetaData, create_engine, inspect
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from config import settings

ALEMBIC_INI = Path(__file__).parents[3] / "alembic.ini"

# Gives every constraint and index a predictable name, so that migrations can
# refer to them (Alembic cannot alter or drop an unnamed constraint).
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


engine = create_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def alembic_config() -> Config:
    config = Config(ALEMBIC_INI)
    # Keep the app's (uvicorn's) logging as it is.
    config.attributes["configure_logger"] = False
    return config


def migrate():
    """Bring the database schema up to date (`alembic upgrade head`)."""
    config = alembic_config()
    if _created_before_alembic():
        command.stamp(config, INITIAL_REVISION)
    command.upgrade(config, "head")


# Databases created with `Base.metadata.create_all`, before Alembic was
# introduced, already hold the tables of the initial migration but have no
# revision recorded. They are marked as being at that migration instead of
# failing on "table already exists".
INITIAL_REVISION = "39d34bbc2904"
INITIAL_TABLES = {"users", "pass_types", "client_passes", "pass_usages"}


def _created_before_alembic() -> bool:
    # Checks the revision rather than whether `alembic_version` exists: a failed
    # first upgrade on SQLite leaves that table behind, empty.
    with engine.connect() as connection:
        tables = set(inspect(connection).get_table_names())
        revision = MigrationContext.configure(connection).get_current_revision()
    return revision is None and INITIAL_TABLES <= tables
