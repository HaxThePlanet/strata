"""Database configuration and session management."""

from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import get_settings

settings = get_settings()

# Create async engine
engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    pool_size=20,
    max_overflow=10,
    pool_pre_ping=True,
)

# Create session factory
async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


class Base(DeclarativeBase):
    """Base class for all database models."""

    pass


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency that provides a database session."""
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# Type alias for dependency injection
DbSession = Annotated[AsyncSession, Depends(get_db)]


# TimescaleDB engine (for metrics)
timescale_engine = create_async_engine(
    settings.timescale_url,
    echo=settings.debug,
    pool_size=30,
    max_overflow=20,
    pool_pre_ping=True,
)

timescale_session_maker = async_sessionmaker(
    timescale_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_timescale_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency that provides a TimescaleDB session for metrics."""
    async with timescale_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


TimescaleSession = Annotated[AsyncSession, Depends(get_timescale_db)]
