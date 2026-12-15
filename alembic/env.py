from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

# Importing the table modules registers their tables on Base.metadata, which
# autogenerate compares against the database. Import every new one here.
import auth.schema  # noqa: F401
import passes.schema  # noqa: F401
import schedule.schema  # noqa: F401
from common.db.database import Base
from config import settings

config = context.config

# Skipped when the app runs migrations on startup, so that Alembic does not
# replace the logging set up by uvicorn.
if config.config_file_name is not None and config.attributes.get(
    "configure_logger", True
):
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

# SQLite cannot ALTER most things in place; batch mode recreates the table
# instead. It has no effect on other databases.
RENDER_AS_BATCH = settings.DATABASE_URL.startswith("sqlite")


def run_migrations_offline() -> None:
    """Emit the migrations as SQL (`alembic upgrade head --sql`)."""
    context.configure(
        url=settings.DATABASE_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=RENDER_AS_BATCH,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run the migrations against the database."""
    connection = config.attributes.get("connection")
    if connection is not None:
        # A connection passed in by the caller (e.g. tests).
        _run(connection)
        return

    engine = create_engine(settings.DATABASE_URL, poolclass=pool.NullPool)
    with engine.connect() as connection:
        _run(connection)


def _run(connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        render_as_batch=RENDER_AS_BATCH,
    )
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
