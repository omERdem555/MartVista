from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, Optional, Set, Tuple
from uuid import UUID

from fastapi import WebSocket
from starlette.websockets import WebSocketDisconnect


logger = logging.getLogger(__name__)


class RealtimeHub:
    """Process-local, role and table scoped WebSocket event hub."""

    def __init__(self) -> None:
        self._connections: Dict[
            WebSocket,
            Tuple[Set[str], Optional[str], Optional[UUID], Optional[str], Optional[UUID]],
        ] = {}
        self._lock = asyncio.Lock()

    async def connect(
        self,
        websocket: WebSocket,
        roles: Optional[Set[str]] = None,
        table_session_id: Optional[UUID] = None,
        user_id: Optional[str] = None,
        qr_token: Optional[str] = None,
        table_id: Optional[UUID] = None,
    ) -> None:
        if websocket.application_state.name == "CONNECTING":
            await websocket.accept()
        async with self._lock:
            self._connections[websocket] = (roles or set(), user_id, table_session_id, qr_token, table_id)

    async def disconnect(self, websocket: WebSocket) -> None:
        async with self._lock:
            self._connections.pop(websocket, None)

    async def publish(
        self,
        event: str,
        *,
        roles: set[str] | None = None,
        table_session_id: UUID | None = None,
        table_id: UUID | None = None,
        user_ids: set[str] | None = None,
        payload: Optional[Dict[str, Any]] = None,
    ) -> None:
        message = {"type": "event", "event": event, "payload": payload or {}}
        async with self._lock:
            if user_ids is not None:
                recipients = [
                    socket
                    for socket, (socket_roles, user_id, _, _, _) in self._connections.items()
                    if user_id is not None
                    and user_id in user_ids
                    and (
                        roles is None
                        or bool(socket_roles.intersection(roles))
                    )
                ]
            elif event in {"staff.access_revoked", "table.open_request.resolved"} and payload:
                recipients = [
                    socket
                    for socket, (socket_roles, user_id, _, qr_token, socket_table_id) in self._connections.items()
                    if (
                        event == "staff.access_revoked"
                        and payload.get("user_id") == user_id
                    ) or (
                        event == "table.open_request.resolved"
                        and (
                            bool(roles and socket_roles.intersection(roles))
                            or (
                                user_id is None
                                and qr_token is not None
                                and socket_table_id == table_id
                            )
                        )
                    )
                ]
            elif roles is None and table_session_id is None:
                recipients = list(self._connections)
            else:
                recipients = [
                    socket
                    for socket, (socket_roles, _, socket_table_session_id, _, _) in self._connections.items()
                    if (
                        (roles is not None and bool(socket_roles.intersection(roles)))
                        or (
                            table_session_id is not None
                            and socket_table_session_id == table_session_id
                        )
                    )
                ]

        failed = []
        for socket in recipients:
            try:
                await socket.send_json(message)
            except (RuntimeError, WebSocketDisconnect, OSError):
                failed.append(socket)
            except Exception:
                logger.exception("WebSocket event delivery failed: %s", event)
                failed.append(socket)
        for socket in failed:
            await self.disconnect(socket)


realtime_hub = RealtimeHub()


async def publish_realtime_event(
    event: str,
    *,
    roles: Optional[Set[str]] = None,
    table_session_id: Optional[UUID] = None,
    table_id: Optional[UUID] = None,
    user_ids: Optional[Set[str]] = None,
    payload: Optional[Dict[str, Any]] = None,
) -> None:
    """Publish a committed event and never make the HTTP write fail on delivery."""
    try:
        await realtime_hub.publish(
            event,
            roles=roles,
            table_session_id=table_session_id,
            table_id=table_id,
            user_ids=user_ids,
            payload=payload,
        )
    except Exception:
        logger.exception("WebSocket event publication failed: %s", event)
