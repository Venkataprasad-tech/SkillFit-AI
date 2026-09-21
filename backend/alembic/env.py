import asyncio
import os
import sys
from logging.config import fileConfig

from alembic import context


# ==========================================================
# WINDOWS ASYNCIO FIX
# ==========================================================
#
# psycopg async connections cannot use the default
# Windows ProactorEventLoop.
#
# Alembic runs outside Uvicorn, so explicitly use the
# Selector event loop for migration commands.
#
# ==========================================================

if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(
        asyncio.WindowsSelectorEventLoopPolicy()
    )


# ==========================================================
# MAKE BACKEND DIRECTORY IMPORTABLE
# ==========================================================

BASE_DIR = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__),
        "..",
    )
)

if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)


# ==========================================================
# APPLICATION IMPORTS
# ==========================================================

from app.core.database import Base, engine

# Import every SQLAlchemy model so that all models are
# registered inside Base.metadata before autogeneration.
from app.models.admin import Admin
from app.models.candidate import Candidate


# ==========================================================
# ALEMBIC CONFIGURATION
# ==========================================================

config = context.config


if config.config_file_name is not None:
    fileConfig(
        config.config_file_name
    )


# ==========================================================
# TARGET METADATA
# ==========================================================

target_metadata = Base.metadata


# ==========================================================
# OFFLINE MIGRATIONS
# ==========================================================

def run_migrations_offline() -> None:
    """
    Run migrations without opening a database connection.
    """

    url = engine.sync_engine.url.render_as_string(
        hide_password=False
    )

    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={
            "paramstyle": "named"
        },
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


# ==========================================================
# ONLINE MIGRATION CONFIGURATION
# ==========================================================

def do_run_migrations(connection) -> None:
    """
    Configure Alembic using a database connection.
    """

    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


# ==========================================================
# ASYNC ONLINE MIGRATIONS
# ==========================================================

async def run_async_migrations() -> None:
    """
    Run Alembic migrations using the application's
    asynchronous SQLAlchemy engine.
    """

    async with engine.connect() as connection:

        await connection.run_sync(
            do_run_migrations
        )


    # Dispose the engine after migration work.
    await engine.dispose()


# ==========================================================
# ENTRY POINT
# ==========================================================

if context.is_offline_mode():

    run_migrations_offline()

else:

    asyncio.run(
        run_async_migrations()
    )