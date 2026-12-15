import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.pool import StaticPool

from common.db.database import Base, alembic_config


def _migrate(connection, revision: str, downgrade: bool = False) -> None:
    config = alembic_config()
    config.attributes["connection"] = connection
    (command.downgrade if downgrade else command.upgrade)(config, revision)


def test_migrations_match_models():
    """
    Fails when a model was changed without a migration: run
    `uv run alembic revision --autogenerate -m "..."` and review the result.
    """
    engine = create_engine("sqlite://", poolclass=StaticPool)
    with engine.connect() as connection:
        _migrate(connection, "head")
        context = MigrationContext.configure(connection, opts={"render_as_batch": True})
        assert compare_metadata(context, Base.metadata) == []


def test_downgrade_to_base():
    engine = create_engine("sqlite://", poolclass=StaticPool)
    with engine.connect() as connection:
        _migrate(connection, "head")
        _migrate(connection, "base", downgrade=True)
        assert inspect(connection).get_table_names() == ["alembic_version"]


@pytest.mark.parametrize("failed_upgrade_before", [False, True])
def test_migrate_adopts_database_created_before_alembic(
    tmp_path, monkeypatch, failed_upgrade_before
):
    """
    A database made by `create_all` (with the tables of the initial migration) is
    stamped and then upgraded instead of failing on startup, also after a failed
    upgrade left an empty `alembic_version` table behind.
    """
    from common.db import database
    from config import settings

    url = f"sqlite:///{tmp_path / 'old.db'}"
    engine = create_engine(url)
    Base.metadata.create_all(
        engine, tables=[Base.metadata.tables[t] for t in database.INITIAL_TABLES]
    )
    if failed_upgrade_before:
        with engine.begin() as connection:
            connection.execute(
                text("CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL)")
            )
    monkeypatch.setattr(settings, "DATABASE_URL", url)
    monkeypatch.setattr(database, "engine", engine)

    database.migrate()

    with engine.connect() as connection:
        context = MigrationContext.configure(connection)
        head = ScriptDirectory.from_config(alembic_config()).get_current_head()
        assert context.get_current_revision() == head
    engine.dispose()
