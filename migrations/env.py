"""Alembic setup. It uses the same database settings as the app."""

from logging.config import fileConfig

from alembic import context

from app.repositories import donations, messages, users  # noqa: F401  # Alembic must know every table
from app.repositories.database import Base, engine

if context.config.config_file_name:
    fileConfig(context.config.config_file_name)

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
