from __future__ import annotations

import os
from logging.config import fileConfig

from sqlalchemy import engine_from_config, event, pool

from alembic import context
from app.adapters.db.models import Base
from app.adapters.db.sqlite_url import normalize_sqlite_url

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)


def _effective_url() -> str:
    """URL ya normalizada: entorno (CI) o la declarada en ``alembic.ini``."""

    override = os.environ.get("DOCLENZ_DB_URL")
    return normalize_sqlite_url(override or config.get_main_option("sqlalchemy.url"))


def _set_effective_url() -> None:
    """Fija la URL normalizada para que ``engine_from_config`` la consuma."""

    config.set_main_option("sqlalchemy.url", _effective_url().replace("%", "%%"))


_set_effective_url()
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=_effective_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    if connectable.dialect.name == "sqlite":

        @event.listens_for(connectable, "connect")
        def _sqlite_foreign_keys(dbapi_connection: object, _: object) -> None:
            cursor = dbapi_connection.cursor()  # type: ignore[attr-defined]
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            render_as_batch=connection.dialect.name == "sqlite",
        )
        with context.begin_transaction():
            context.run_migrations()
    connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
