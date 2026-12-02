import json
from uuid import uuid4

import pytest
from fastapi import WebSocketException
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.api.dependencies import (
    websocket_kullanicisini_dogrula,
    websocket_rollerini_gerektir,
)
from app.core.config import get_settings
from app.core.exceptions import AppException
from app.core.guvenlik import parola_dogrula, parola_hashle
from app.db.session import get_db_session
from app.main import app
from app.models import Kullanici, Rol
from app.services.kimlik import KimlikService


class DenemeWebSocket:
    def __init__(self, ilk_mesaj: str) -> None:
        self.ilk_mesaj = ilk_mesaj
        self.kabul_edildi = False
        self.kapatma_kodu = None

    async def accept(self) -> None:
        self.kabul_edildi = True

    async def receive_text(self) -> str:
        return self.ilk_mesaj

    async def close(self, code: int) -> None:
        self.kapatma_kodu = code


async def test_last_active_admin_cannot_be_demoted() -> None:
    yonetici = Kullanici(
        kullanici_adi="test-yonetici",
        ad_soyad="Test Yönetici",
        parola_hash="unused",
        aktif_mi=True,
        roller=[
            Rol(
                kod="YONETICI",
                ad="Yönetici",
                aktif_mi=True,
            )
        ],
    )
    garson_rolu = Rol(kod="GARSON", ad="Garson", aktif_mi=True)

    class TekYoneticiliDepo:
        async def kimlikle_getir(self, _kullanici_id):
            assert _kullanici_id is not None
            return yonetici

        async def rol_kodlariyla_getir(self, _rol_kodlari):
            assert "GARSON" in _rol_kodlari
            return [garson_rolu]

        async def aktif_yonetici_sayisi(self):
            return 1

    service = KimlikService(TekYoneticiliDepo())
    with pytest.raises(AppException) as hata:
        await service.kullanici_rollerini_degistir(
            uuid4(),
            ["GARSON"],
        )
    assert hata.value.status_code == 409


async def test_parola_hash_ve_dogrulama() -> None:
    parola = "Guclu-Parola-123!"
    parola_hashi = parola_hashle(parola)

    assert parola_hashi != parola
    assert parola_dogrula(parola_hashi, parola)
    assert not parola_dogrula(parola_hashi, "Yanlis-Parola-123!")


async def test_login_kullanici_bilgisi_ve_yonetici_yetkisi() -> None:
    engine = create_async_engine(
        get_settings().database_url,
        pool_pre_ping=True,
    )
    connection = await engine.connect()
    transaction = await connection.begin()
    session_factory = async_sessionmaker(
        bind=connection,
        expire_on_commit=False,
        join_transaction_mode="create_savepoint",
    )
    try:
        async with session_factory() as session:
            async def override_get_db_session():
                yield session

            app.dependency_overrides[get_db_session] = override_get_db_session
            garson_rolu = await session.scalar(
                select(Rol).where(Rol.kod == "GARSON")
            )
            yonetici_rolu = await session.scalar(
                select(Rol).where(Rol.kod == "YONETICI")
            )
            mudur_rolu = await session.scalar(
                select(Rol).where(Rol.kod == "MUDUR")
            )
            assert garson_rolu is not None
            assert yonetici_rolu is not None
            assert mudur_rolu is not None

            kullanici_adi = f"auth-test-{uuid4().hex[:12]}"
            garson = Kullanici(
                kullanici_adi=kullanici_adi,
                ad_soyad="Test Garson",
                parola_hash=parola_hashle("Guclu-Parola-123!"),
                roller=[garson_rolu],
            )
            yonetici = Kullanici(
                kullanici_adi=f"admin-test-{uuid4().hex[:12]}",
                ad_soyad="Test Yönetici",
                parola_hash=parola_hashle("Yonetici-Parola-123!"),
                roller=[yonetici_rolu],
            )
            mudur_adi = f"mudur-test-{uuid4().hex[:12]}"
            mudur = Kullanici(
                kullanici_adi=mudur_adi,
                ad_soyad="Test Müdür",
                parola_hash=parola_hashle("Mudur-Parola-123!"),
                roller=[mudur_rolu],
            )
            session.add_all([garson, yonetici, mudur])
            await session.flush()

            transport = ASGITransport(app=app)
            async with AsyncClient(
                transport=transport,
                base_url="http://test",
            ) as client:
                giris = await client.post(
                    "/api/kimlik/giris",
                    json={
                        "kullanici_adi": kullanici_adi,
                        "parola": "Guclu-Parola-123!",
                    },
                )
                assert giris.status_code == 200
                token = giris.json()["erisim_tokeni"]
                assert giris.json()["token_turu"] == "bearer"
                assert giris.json()["gecerlilik_suresi_saniye"] == 1800

                websocket = DenemeWebSocket(
                    json.dumps({"erisim_tokeni": token})
                )
                websocket_kullanicisi = await websocket_kullanicisini_dogrula(
                    websocket,
                    session,
                )
                assert websocket.kabul_edildi
                await websocket_rollerini_gerektir(
                    websocket,
                    websocket_kullanicisi,
                    "GARSON",
                )

                yetkisiz_websocket = DenemeWebSocket(
                    json.dumps({"erisim_tokeni": token})
                )
                websocket_kullanicisi = await websocket_kullanicisini_dogrula(
                    yetkisiz_websocket,
                    session,
                )
                with pytest.raises(WebSocketException):
                    await websocket_rollerini_gerektir(
                        yetkisiz_websocket,
                        websocket_kullanicisi,
                        "YONETICI",
                    )
                assert yetkisiz_websocket.kapatma_kodu == 4403

                ben = await client.get(
                    "/api/kimlik/ben",
                    headers={"Authorization": f"Bearer {token}"},
                )
                assert ben.status_code == 200
                assert ben.json()["kullanici_adi"] == kullanici_adi
                assert "parola_hash" not in ben.json()
                assert ben.json()["roller"][0]["kod"] == "GARSON"

                kimliksiz_ben = await client.get("/api/kimlik/ben")
                assert kimliksiz_ben.status_code == 401

                bozuk_token = await client.get(
                    "/api/kimlik/ben",
                    headers={"Authorization": "Bearer bozuk"},
                )
                assert bozuk_token.status_code == 401

                yetkisiz_liste = await client.get(
                    "/api/kullanicilar",
                    headers={"Authorization": f"Bearer {token}"},
                )
                assert yetkisiz_liste.status_code == 403

                hatali_giris = await client.post(
                    "/api/kimlik/giris",
                    json={
                        "kullanici_adi": kullanici_adi,
                        "parola": "Yanlis-Parola-123!",
                    },
                )
                assert hatali_giris.status_code == 401

                mudur_girisi = await client.post(
                    "/api/kimlik/giris",
                    json={
                        "kullanici_adi": mudur_adi,
                        "parola": "Mudur-Parola-123!",
                    },
                )
                assert mudur_girisi.status_code == 200
                mudur_tokeni = mudur_girisi.json()["erisim_tokeni"]
                mudur_headers = {
                    "Authorization": f"Bearer {mudur_tokeni}",
                }
                mudur_bilgisi = await client.get(
                    "/api/kimlik/ben",
                    headers=mudur_headers,
                )
                assert mudur_bilgisi.status_code == 200
                assert mudur_bilgisi.json()["roller"][0]["kod"] == "MUDUR"

                mudur_personel_listesi = await client.get(
                    "/api/kullanicilar",
                    headers=mudur_headers,
                )
                assert mudur_personel_listesi.status_code == 200

                mudur_kullanici_olusturma = await client.post(
                    "/api/kullanicilar",
                    headers=mudur_headers,
                    json={
                        "kullanici_adi": f"unauthorized-{uuid4().hex[:8]}",
                        "ad_soyad": "Yetkisiz Deneme",
                        "parola": "Yetkisiz-Parola-123!",
                        "rol_kodlari": ["GARSON"],
                    },
                )
                assert mudur_kullanici_olusturma.status_code == 403

                yonetici_girisi = await client.post(
                    "/api/kimlik/giris",
                    json={
                        "kullanici_adi": yonetici.kullanici_adi,
                        "parola": "Yonetici-Parola-123!",
                    },
                )
                assert yonetici_girisi.status_code == 200
                yonetici_tokeni = yonetici_girisi.json()["erisim_tokeni"]
                headers = {"Authorization": f"Bearer {yonetici_tokeni}"}

                kullanicilar = await client.get(
                    "/api/kullanicilar",
                    headers=headers,
                )
                assert kullanicilar.status_code == 200
                assert all(
                    "parola_hash" not in kayit for kayit in kullanicilar.json()
                )

                yeni_kullanici = await client.post(
                    "/api/kullanicilar",
                    headers=headers,
                    json={
                        "kullanici_adi": f"New-Staff-{uuid4().hex[:8]}",
                        "ad_soyad": "Yeni Personel",
                        "parola": "Yeni-Personel-Parolasi-1!",
                        "rol_kodlari": ["BAR"],
                    },
                )
                assert yeni_kullanici.status_code == 201
                assert yeni_kullanici.json()["kullanici_adi"].islower()
                assert yeni_kullanici.json()["roller"][0]["kod"] == "BAR"
    finally:
        app.dependency_overrides.pop(get_db_session, None)
        await transaction.rollback()
        await connection.close()
        await engine.dispose()
