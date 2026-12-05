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

        async def yonetim_icin_getir(
            self,
            _kullanici_id,
            kilitle=False,
        ):
            assert _kullanici_id is not None
            assert kilitle is True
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


@pytest.mark.asyncio
async def test_public_registration_waits_for_admin_approval() -> None:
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
            admin_role = await session.scalar(
                select(Rol).where(Rol.kod == "YONETICI")
            )
            garson_role = await session.scalar(
                select(Rol).where(Rol.kod == "GARSON")
            )
            bar_role = await session.scalar(
                select(Rol).where(Rol.kod == "BAR")
            )
            kasa_role = await session.scalar(
                select(Rol).where(Rol.kod == "KASA")
            )
            assert admin_role is not None
            assert garson_role is not None
            assert bar_role is not None
            assert kasa_role is not None
            admin = Kullanici(
                kullanici_adi=f"approval-admin-{uuid4().hex[:8]}",
                ad_soyad="Onay Yöneticisi",
                parola_hash=parola_hashle("Yonetici-Parolasi-123!"),
                roller=[admin_role],
            )
            session.add(admin)
            await session.flush()

            async def override_get_db_session():
                yield session

            app.dependency_overrides[get_db_session] = override_get_db_session
            transport = ASGITransport(app=app)
            async with AsyncClient(
                transport=transport,
                base_url="http://test",
            ) as client:
                kullanici_adi = f"basvuru-{uuid4().hex[:10]}"
                kayit = await client.post(
                    "/api/kimlik/kayit",
                    json={
                        "kullanici_adi": kullanici_adi,
                        "ad_soyad": "Yeni Personel",
                        "parola": "Personel-Parolasi-123!",
                        "rol_kodlari": ["GARSON", "BAR"],
                    },
                )
                assert kayit.status_code == 202
                assert "yönetici tarafından onaylandıktan sonra" in (
                    kayit.json()["mesaj"]
                )
                reddedilecek_kullanici_adi = f"reddet-{uuid4().hex[:10]}"
                reddedilecek_kayit = await client.post(
                    "/api/kimlik/kayit",
                    json={
                        "kullanici_adi": reddedilecek_kullanici_adi,
                        "ad_soyad": "Reddedilecek Personel",
                        "parola": "Personel-Parolasi-123!",
                        "rol_kodlari": ["KASA"],
                    },
                )
                assert reddedilecek_kayit.status_code == 202

                basvurular = await client.get(
                    "/api/kullanicilar/onay-bekleyenler",
                )
                assert basvurular.status_code == 401

                reddedilen_yonetici_basvurusu = await client.post(
                    "/api/kimlik/kayit",
                    json={
                        "kullanici_adi": f"admin-self-{uuid4().hex[:8]}",
                        "ad_soyad": "Yetki İsteyen",
                        "parola": "Personel-Parolasi-123!",
                        "rol_kodlari": ["YONETICI"],
                    },
                )
                assert reddedilen_yonetici_basvurusu.status_code == 422

                giris_oncesi_onay = await client.post(
                    "/api/kimlik/giris",
                    json={
                        "kullanici_adi": kullanici_adi,
                        "parola": "Personel-Parolasi-123!",
                    },
                )
                assert giris_oncesi_onay.status_code == 401

                admin_girisi = await client.post(
                    "/api/kimlik/giris",
                    json={
                        "kullanici_adi": admin.kullanici_adi,
                        "parola": "Yonetici-Parolasi-123!",
                    },
                )
                assert admin_girisi.status_code == 200
                admin_token = admin_girisi.json()["erisim_tokeni"]
                admin_headers = {
                    "Authorization": f"Bearer {admin_token}",
                }

                basvurular = await client.get(
                    "/api/kullanicilar/onay-bekleyenler",
                    headers=admin_headers,
                )
                assert basvurular.status_code == 200
                assert len(basvurular.json()) == 2
                basvuru = next(
                    basvuru
                    for basvuru in basvurular.json()
                    if basvuru["kullanici_adi"] == kullanici_adi
                )
                reddedilecek_basvuru = next(
                    basvuru
                    for basvuru in basvurular.json()
                    if basvuru["kullanici_adi"] == reddedilecek_kullanici_adi
                )
                assert basvuru["kullanici_adi"] == kullanici_adi
                assert basvuru["aktif_mi"] is False
                assert basvuru["onay_bekliyor"] is True
                assert {
                    rol["kod"] for rol in basvuru["roller"]
                } == {"GARSON", "BAR"}

                onaysiz = Kullanici(
                    kullanici_adi=f"nonadmin-{uuid4().hex[:8]}",
                    ad_soyad="Yetkisiz Onay",
                    parola_hash=parola_hashle("Garson-Parolasi-123!"),
                    roller=[garson_role],
                )
                session.add(onaysiz)
                await session.flush()
                nonadmin_girisi = await client.post(
                    "/api/kimlik/giris",
                    json={
                        "kullanici_adi": onaysiz.kullanici_adi,
                        "parola": "Garson-Parolasi-123!",
                    },
                )
                assert nonadmin_girisi.status_code == 200
                nonadmin_headers = {
                    "Authorization": (
                        f"Bearer {nonadmin_girisi.json()['erisim_tokeni']}"
                    ),
                }
                yetkisiz_onay = await client.post(
                    f"/api/kullanicilar/{basvuru['id']}/onayla",
                    headers=nonadmin_headers,
                )
                assert yetkisiz_onay.status_code == 403
                yetkisiz_red = await client.post(
                    f"/api/kullanicilar/{reddedilecek_basvuru['id']}/reddet",
                    headers=nonadmin_headers,
                )
                assert yetkisiz_red.status_code == 403
                yetkisiz_parola = await client.patch(
                    f"/api/kullanicilar/{basvuru['id']}/parola",
                    headers=nonadmin_headers,
                    json={"parola": "Yeni-Parola-123!"},
                )
                assert yetkisiz_parola.status_code == 403
                yetkisiz_silme = await client.delete(
                    f"/api/kullanicilar/{basvuru['id']}",
                    headers=nonadmin_headers,
                )
                assert yetkisiz_silme.status_code == 403
                kisa_parola = await client.patch(
                    f"/api/kullanicilar/{basvuru['id']}/parola",
                    headers=admin_headers,
                    json={"parola": "Kisa-123!"},
                )
                assert kisa_parola.status_code == 422

                onay = await client.post(
                    f"/api/kullanicilar/{basvuru['id']}/onayla",
                    headers=admin_headers,
                )
                assert onay.status_code == 200
                assert onay.json()["aktif_mi"] is True
                assert onay.json()["onay_bekliyor"] is False

                giris_sonrasi_onay = await client.post(
                    "/api/kimlik/giris",
                    json={
                        "kullanici_adi": kullanici_adi,
                        "parola": "Personel-Parolasi-123!",
                    },
                )
                assert giris_sonrasi_onay.status_code == 200

                rol_guncelleme = await client.put(
                    f"/api/kullanicilar/{basvuru['id']}/roller",
                    headers=admin_headers,
                    json={"rol_kodlari": ["KASA"]},
                )
                assert rol_guncelleme.status_code == 200
                assert {
                    rol["kod"] for rol in rol_guncelleme.json()["roller"]
                } == {"KASA"}

                parola_guncelleme = await client.patch(
                    f"/api/kullanicilar/{basvuru['id']}/parola",
                    headers=admin_headers,
                    json={"parola": "Yeni-Personel-Parolasi-123!"},
                )
                assert parola_guncelleme.status_code == 200
                assert "parola_hash" not in parola_guncelleme.json()
                eski_parola_girisi = await client.post(
                    "/api/kimlik/giris",
                    json={
                        "kullanici_adi": kullanici_adi,
                        "parola": "Personel-Parolasi-123!",
                    },
                )
                assert eski_parola_girisi.status_code == 401
                yeni_parola_girisi = await client.post(
                    "/api/kimlik/giris",
                    json={
                        "kullanici_adi": kullanici_adi,
                        "parola": "Yeni-Personel-Parolasi-123!",
                    },
                )
                assert yeni_parola_girisi.status_code == 200

                kendi_hesabini_silme = await client.delete(
                    f"/api/kullanicilar/{admin.id}",
                    headers=admin_headers,
                )
                assert kendi_hesabini_silme.status_code == 409
                silme = await client.delete(
                    f"/api/kullanicilar/{basvuru['id']}",
                    headers=admin_headers,
                )
                assert silme.status_code == 204
                silinen_hesap_girisi = await client.post(
                    "/api/kimlik/giris",
                    json={
                        "kullanici_adi": kullanici_adi,
                        "parola": "Yeni-Personel-Parolasi-123!",
                    },
                )
                assert silinen_hesap_girisi.status_code == 401
                kullanicilar = await client.get(
                    "/api/kullanicilar",
                    headers=admin_headers,
                )
                assert kullanicilar.status_code == 200
                assert all(
                    kullanici["id"] != basvuru["id"]
                    for kullanici in kullanicilar.json()
                )

                red = await client.post(
                    f"/api/kullanicilar/{reddedilecek_basvuru['id']}/reddet",
                    headers=admin_headers,
                )
                assert red.status_code == 200
                assert red.json()["aktif_mi"] is False
                assert red.json()["onay_bekliyor"] is False

                giris_sonrasi_red = await client.post(
                    "/api/kimlik/giris",
                    json={
                        "kullanici_adi": reddedilecek_kullanici_adi,
                        "parola": "Personel-Parolasi-123!",
                    },
                )
                assert giris_sonrasi_red.status_code == 401

                basvurular = await client.get(
                    "/api/kullanicilar/onay-bekleyenler",
                    headers=admin_headers,
                )
                assert basvurular.status_code == 200
                assert basvurular.json() == []
    finally:
        app.dependency_overrides.pop(get_db_session, None)
        await transaction.rollback()
        await connection.close()
        await engine.dispose()
