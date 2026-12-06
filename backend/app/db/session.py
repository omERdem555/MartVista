from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Any, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import get_settings


settings = get_settings()


engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    pool_pre_ping=True,
)


AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
            await _commit_realtime_events(session)
        except Exception:
            await session.rollback()
            raise


async def _commit_realtime_events(session: AsyncSession) -> None:
    """Dispatch queued events only after the request transaction commits."""
    from app.core.realtime import publish_realtime_event

    events: list[dict[str, Any]] = session.info.pop("realtime_events", [])
    for event in events:
        await publish_realtime_event(**event)


def queue_realtime_event(
    session: AsyncSession,
    event: str,
    *,
    roles: set[str] | None = None,
    table_session_id: Optional[UUID] = None,
    table_id: Optional[UUID] = None,
    payload: dict[str, Any] | None = None,
) -> None:
    session.info.setdefault("realtime_events", []).append({
        "event": event,
        "roles": roles,
        "table_session_id": table_session_id,
        "table_id": table_id,
        "payload": payload,
    })
