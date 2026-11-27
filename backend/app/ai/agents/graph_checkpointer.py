from __future__ import annotations

import asyncio
import sys
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from app.core.config import settings


# -------------------------------------------------------------
# Windows asyncio compatibility
# -------------------------------------------------------------
#
# Psycopg async connections do not work with the default
# Windows ProactorEventLoop. Use the SelectorEventLoop instead.
#
# This is required before asyncio creates the event loop.
#
if sys.platform == "win32":
    asyncio.set_event_loop_policy(
        asyncio.WindowsSelectorEventLoopPolicy()
    )


def get_checkpoint_database_url() -> str:
    """
    Get a PostgreSQL connection URL suitable for psycopg.
    """

    database_url = settings.database_url

    # Convert SQLAlchemy asyncpg URL if used.
    if database_url.startswith("postgresql+asyncpg://"):
        return database_url.replace(
            "postgresql+asyncpg://",
            "postgresql://",
            1,
        )

    # Convert SQLAlchemy psycopg URL if used.
    if database_url.startswith("postgresql+psycopg://"):
        return database_url.replace(
            "postgresql+psycopg://",
            "postgresql://",
            1,
        )

    return database_url


@asynccontextmanager
async def create_checkpointer() -> AsyncIterator[AsyncPostgresSaver]:
    """
    Create a PostgreSQL-backed LangGraph checkpointer.

    The PostgreSQL checkpointer is kept alive for the
    duration of the surrounding async context.
    """

    database_url = get_checkpoint_database_url()

    async with AsyncPostgresSaver.from_conn_string(
        database_url,
    ) as checkpointer:

        # Creates LangGraph checkpoint tables when needed.
        await checkpointer.setup()

        yield checkpointer


def build_thread_config(interview_id: str) -> dict[str, Any]:
    """
    Build the LangGraph configuration for one interview.

    Each interview gets its own thread_id.
    """

    return {
        "configurable": {
            "thread_id": interview_id,
        }
    }