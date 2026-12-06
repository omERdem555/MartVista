import asyncio
import hashlib
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy import select
from starlette.websockets import WebSocketState

from app.core.realtime import realtime_hub
from app.db.session import AsyncSessionLocal
from app.core.guvenlik import erisim_tokenini_coz
from jwt import InvalidTokenError
from app.models import MasaOturumu, MusteriOturumu
from app.repositories.kullanici import KullaniciRepository


router = APIRouter(tags=["Gerçek zamanlı iletişim"])
_PERSONEL_ROLLERI = {"GARSON", "BAR", "MUTFAK", "KASA", "YONETICI", "MUDUR"}


async def _socket_loop(websocket: WebSocket) -> None:
    await websocket.send_json({"type": "ready"})
    while True:
        mesaj = await websocket.receive_json()
        if mesaj == {"type": "ping"}:
            await websocket.send_json({"type": "pong"})


@router.websocket("/ws/personel")
async def personel_websocket(websocket: WebSocket) -> None:
    try:
        async with AsyncSessionLocal() as session:
            await websocket.accept()
            try:
                kimlik = await asyncio.wait_for(websocket.receive_json(), timeout=10)
                token = kimlik.get("erisim_tokeni") if isinstance(kimlik, dict) else None
                if not isinstance(token, str):
                    await websocket.close(code=4401)
                    return
                try:
                    kullanici_id = erisim_tokenini_coz(token)
                except (InvalidTokenError, ValueError):
                    await websocket.close(code=4401)
                    return
                kullanici = await KullaniciRepository(session).kimlikle_getir(kullanici_id)
            except (asyncio.TimeoutError, WebSocketDisconnect):
                await websocket.close(code=4401)
                return
            if kullanici is None:
                await websocket.close(code=4401)
                return
            roller = {
                rol.kod for rol in kullanici.roller
                if rol.aktif_mi and rol.kod in _PERSONEL_ROLLERI
            }
            if not kullanici.aktif_mi or kullanici.silinme_tarihi is not None or not roller:
                await websocket.close(code=4403)
                return
            secili_rol = kimlik.get("aktif_rol") if isinstance(kimlik, dict) else None
            if secili_rol is not None:
                if not isinstance(secili_rol, str) or secili_rol not in roller:
                    await websocket.close(code=4403)
                    return
                roller = {secili_rol}
            await realtime_hub.connect(websocket, roller, user_id=str(kullanici.id))
        await _socket_loop(websocket)
    except WebSocketDisconnect:
        pass
    finally:
        await realtime_hub.disconnect(websocket)


@router.websocket("/ws/musteri")
async def musteri_websocket(websocket: WebSocket) -> None:
    await websocket.accept()
    try:
        kimlik = await asyncio.wait_for(websocket.receive_json(), timeout=10)
        anahtar = (
            kimlik.get("musteri_oturumu_anahtari")
            if isinstance(kimlik, dict)
            else None
        )
        if not isinstance(anahtar, str) or not anahtar:
            await websocket.close(code=4401)
            return

        async with AsyncSessionLocal() as session:
            anahtar_hashi = hashlib.sha256(anahtar.encode("utf-8")).hexdigest()
            oturum = await session.scalar(
                select(MusteriOturumu).where(
                    MusteriOturumu.oturum_anahtari_hash == anahtar_hashi,
                    MusteriOturumu.durum == "AKTIF",
                    MusteriOturumu.son_kullanma_tarihi > datetime.now(timezone.utc),
                )
            )
            if oturum is None:
                await websocket.close(code=4401)
                return
            masa_oturumu = await session.get(MasaOturumu, oturum.masa_oturumu_id)
            if masa_oturumu is None or masa_oturumu.durum != "ACIK":
                await websocket.close(code=4401)
                return
            table_session_id = oturum.masa_oturumu_id

        await realtime_hub.connect(websocket, set(), table_session_id)
        await _socket_loop(websocket)
    except (WebSocketDisconnect, asyncio.TimeoutError):
        pass
    except Exception:
        if websocket.client_state == WebSocketState.CONNECTED:
            await websocket.close(code=4401)
    finally:
        await realtime_hub.disconnect(websocket)


@router.websocket("/ws/musteri-bekleyen")
async def musteri_bekleyen_websocket(websocket: WebSocket) -> None:
    await websocket.accept()
    try:
        kimlik = await asyncio.wait_for(websocket.receive_json(), timeout=10)
        qr_token = kimlik.get("qr_token") if isinstance(kimlik, dict) else None
        if not isinstance(qr_token, str) or not qr_token:
            await websocket.close(code=4401)
            return
        async with AsyncSessionLocal() as session:
            from app.models import Table
            masa = await session.scalar(
                select(Table.id).where(Table.qr_token == qr_token, Table.silinme_tarihi.is_(None))
            )
            if masa is None:
                await websocket.close(code=4401)
                return
        await realtime_hub.connect(
            websocket,
            set(),
            None,
            qr_token=qr_token,
            table_id=masa,
        )
        await _socket_loop(websocket)
    except (WebSocketDisconnect, asyncio.TimeoutError):
        pass
    finally:
        await realtime_hub.disconnect(websocket)
