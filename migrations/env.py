"""Alembicu keskkond. Kasutab testides etteantud ühendust, muidu DATABASE_URL-i."""

from alembic import context
from sqlalchemy import engine_from_config, pool

from booking.db import Base, database_url
import booking.models  # noqa: F401  (registreerib mudelid Base.metadata-s)

config = context.config
target_metadata = Base.metadata


def run_migrations(connection):
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        render_as_batch=True,  # SQLite ei toeta ALTER TABLE-t täielikult
    )
    with context.begin_transaction():
        context.run_migrations()


connection = config.attributes.get("connection")
if connection is not None:
    run_migrations(connection)
else:
    section = config.get_section(config.config_ini_section, {})
    section["sqlalchemy.url"] = database_url()
    engine = engine_from_config(section, prefix="sqlalchemy.", poolclass=pool.NullPool)
    with engine.connect() as connection:
        run_migrations(connection)
