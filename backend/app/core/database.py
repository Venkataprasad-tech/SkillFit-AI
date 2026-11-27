import asyncio
import sys
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings


# ----------------------------------------------------------
# Windows + psycopg async compatibility
# ----------------------------------------------------------

if sys.platform == "win32":
    asyncio.set_event_loop_policy(
        asyncio.WindowsSelectorEventLoopPolicy()
    )


# ----------------------------------------------------------
# Database engine
# ----------------------------------------------------------

engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
)


# ----------------------------------------------------------
# Async session
# ----------------------------------------------------------

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


# ----------------------------------------------------------
# SQLAlchemy Base
# ----------------------------------------------------------

class Base(DeclarativeBase):
    pass


# ----------------------------------------------------------
# FastAPI database dependency
# ----------------------------------------------------------

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session