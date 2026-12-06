from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Any, Optional
from uuid import UUID, uuid4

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
            realtime_events = session.info.get("realtime_events", [])
            notification_events = []
            if realtime_events:
                from app.services.bildirim import olaylardan_bildirim_uret

                notification_events = await olaylardan_bildirim_uret(
                    session,
                    realtime_events,
                )
            await session.commit()
            await _commit_realtime_events(
                session,
                realtime_events + notification_events,
            )
        except Exception:
            await session.rollback()
            raise


async def _commit_realtime_events(
    session: AsyncSession,
    events: list[dict[str, Any]] | None = None,
) -> None:
    """Dispatch queued events only after the request transaction commits."""
    from app.core.realtime import publish_realtime_event

    queued_events: list[dict[str, Any]] = (
        events if events is not None else session.info.pop("realtime_events", [])
    )
    session.info.pop("realtime_events", None)
    for event in queued_events:
        public_event = {
            key: value
            for key, value in event.items()
            if key not in {"event_id", "actor_user_id", "actor_type"}
        }
        await publish_realtime_event(**public_event)


def queue_realtime_event(
    session: AsyncSession,
    event: str,
    *,
    roles: set[str] | None = None,
    table_session_id: Optional[UUID] = None,
    table_id: Optional[UUID] = None,
    actor_user_id: Optional[UUID] = None,
    actor_type: str = "SISTEM",
    payload: dict[str, Any] | None = None,
) -> None:
    session.info.setdefault("realtime_events", []).append({
        "event": event,
        "event_id": uuid4(),
        "roles": roles,
        "table_session_id": table_session_id,
        "table_id": table_id,
        "actor_user_id": actor_user_id,
        "actor_type": actor_type,
        "payload": payload,
    })
