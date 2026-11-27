import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

# ==========================================================
# WINDOWS COMPATIBILITY
# ==========================================================
import sys

if sys.platform == "win32":
    asyncio.set_event_loop_policy(
        asyncio.WindowsSelectorEventLoopPolicy()
    )


# ==========================================================
# ROOT CONFIGURATION
# ==========================================================

from app.core.config import settings

# Override the alembic.ini sqlalchemy.url with the one
# dynamically resolved by Pydantic settings.
section = context.config.config_ini_section
context.config.set_section_option(
    "alembic",
    "sqlalchemy.url",
    settings.database_url.replace("%", "%%"),
)


# ==========================================================
# LOGGING
# ==========================================================

if context.config.config_file_name is not None:
    fileConfig(context.config.config_file_name)


# ==========================================================
# METADATA TARGET
# ==========================================================

from app.core.database import Base, engine

# Import every SQLAlchemy model so that all models are
# registered inside Base.metadata before autogeneration.
from app.models.admin import Admin
from app.models.candidate import Candidate
from app.models.interview import Interview, InterviewQuestion, InterviewResponse
from app.models.knowledge import KnowledgeChunk
from app.models.resume import Resume
from app.models.evaluation import InterviewEvaluation
from app.models.result_delivery import CandidateReport, ResultEmailDelivery

# ==========================================================
# ALEMBIC CONFIGURATION
# ==========================================================

config = context.config

# Bind target metadata to SQLAlchemy declarative Base
target_metadata = Base.metadata


# ==========================================================
# OFFLINE MIGRATIONS
# ==========================================================

def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


# ==========================================================
# ONLINE MIGRATIONS
# ==========================================================

def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """In this scenario we need to create an Engine
    and associate a connection with the context.
    """

    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
