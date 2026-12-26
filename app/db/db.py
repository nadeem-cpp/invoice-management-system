# Path: db/db.py
"""
Purpose:
    Manages the async SQLite connection using SQLAlchemy 2.0 + aiosqlite.

What it does:
    - Creates a global async engine and session factory.
    - Turns on SQLite foreign keys for every connection, so ON DELETE CASCADE works.
    - Provides get_session as a FastAPI dependency.
    - Exposes init_db (creates tables) and close_db_conn for app startup/shutdown.
"""
from collections.abc import AsyncIterator

from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import DATABASE_URL
from app.db.base import Base

engine = create_async_engine(DATABASE_URL)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


@event.listens_for(engine.sync_engine, "connect")
def _enable_foreign_keys(dbapi_connection, _record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


async def init_db() -> None:
    # Registers the models on Base.metadata before create_all.
    import app.models  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session


async def close_db_conn() -> None:
    await engine.dispose()
