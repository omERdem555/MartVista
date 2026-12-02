from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.core.guvenlik import erisim_tokeni_olustur
from app.db.session import get_db_session
from app.main import app
from app.models import Kullanici, MasaOturumu, PreparationStation, Rol
from app.repositories.yonetim import YonetimRepository


@pytest.mark.asyncio
async def test_yonetim_crud_ve_rol_yetkileri() -> None:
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
            yonetici_rolu = await session.scalar(
                select(Rol).where(Rol.kod == "YONETICI")
            )
            mudur_rolu = await session.scalar(
                select(Rol).where(Rol.kod == "MUDUR")
            )
            bar_istasyonu = await session.scalar(
                select(PreparationStation).where(
                    PreparationStation.kod == "BAR"
                )
            )
            assert yonetici_rolu is not None
            assert mudur_rolu is not None
            etkin_yonetici_sayisi = (
                await YonetimRepository(session).etkin_yonetici_sayisi()
            )

            yonetici = Kullanici(
                kullanici_adi=f"yonetim-test-{uuid4().hex[:12]}",
                ad_soyad="Yönetim Testi",
                parola_hash="kullanilmaz",
                roller=[yonetici_rolu],
            )
            mudur = Kullanici(
                kullanici_adi=f"mudur-test-{uuid4().hex[:12]}",
                ad_soyad="Müdür Testi",
                parola_hash="kullanilmaz",
                roller=[mudur_rolu],
            )
            session.add_all([yonetici, mudur])
            await session.flush()

            async def override_get_db_session():
                yield session

            app.dependency_overrides[get_db_session] = override_get_db_session
            tasima = ASGITransport(app=app)
            yonetici_basliklari = {
                "Authorization": (
                    f"Bearer {erisim_tokeni_olustur(yonetici.id)[0]}"
                )
            }
            mudur_basliklari = {
                "Authorization": f"Bearer {erisim_tokeni_olustur(mudur.id)[0]}"
            }

            async with AsyncClient(
                transport=tasima,
                base_url="http://test",
            ) as client:
                mudur_kategorileri = await client.get(
                    "/api/yonetim/kategoriler",
                    headers=mudur_basliklari,
                )
                assert mudur_kategorileri.status_code == 200

                yetkisiz_kategori = await client.post(
                    "/api/yonetim/kategoriler",
                    headers=mudur_basliklari,
                    json={"ad": "Yetkisiz kategori"},
                )
                assert yetkisiz_kategori.status_code == 403

                kategori_cevabi = await client.post(
                    "/api/yonetim/kategoriler",
                    headers=yonetici_basliklari,
                    json={"ad": "Yönetim Test Kategorisi"},
                )
                assert kategori_cevabi.status_code == 201
                kategori_id = kategori_cevabi.json()["id"]

                assert bar_istasyonu is not None
                urun_cevabi = await client.post(
                    "/api/yonetim/urunler",
                    headers=yonetici_basliklari,
                    json={
                        "kategori_id": kategori_id,
                        "hazirlama_istasyonu_id": str(bar_istasyonu.id),
                        "ad": "Yönetim Test Ürünü",
                        "fiyat": "15.50",
                    },
                )
                assert urun_cevabi.status_code == 201
                urun_id = urun_cevabi.json()["id"]

                guncel_urun = await client.patch(
                    f"/api/yonetim/urunler/{urun_id}",
                    headers=yonetici_basliklari,
                    json={"fiyat": "18.25"},
                )
                assert guncel_urun.status_code == 200
                assert guncel_urun.json()["fiyat"] == "18.25"

                etkin_kategoriyi_arsivle = await client.delete(
                    f"/api/yonetim/kategoriler/{kategori_id}",
                    headers=yonetici_basliklari,
                )
                assert etkin_kategoriyi_arsivle.status_code == 409

                urun_arsivle = await client.delete(
                    f"/api/yonetim/urunler/{urun_id}",
                    headers=yonetici_basliklari,
                )
                assert urun_arsivle.status_code == 204
                kategori_arsivle = await client.delete(
                    f"/api/yonetim/kategoriler/{kategori_id}",
                    headers=yonetici_basliklari,
                )
                assert kategori_arsivle.status_code == 204

                masa_cevabi = await client.post(
                    "/api/yonetim/masalar",
                    headers=yonetici_basliklari,
                    json={
                        "numara": (uuid4().int % 2_000_000_000) + 10,
                        "ad": "Açık Oturum Masası",
                        "kapasite": 4,
                    },
                )
                assert masa_cevabi.status_code == 201
                masa_id = masa_cevabi.json()["id"]
                session.add(
                    MasaOturumu(
                        masa_id=masa_id,
                        durum="ACIK",
                    )
                )
                await session.flush()

                acik_masayi_kapat = await client.patch(
                    f"/api/yonetim/masalar/{masa_id}",
                    headers=yonetici_basliklari,
                    json={"aktif_mi": False},
                )
                assert acik_masayi_kapat.status_code == 409

                son_yonetici_durumu = await client.patch(
                    f"/api/yonetim/kullanicilar/{yonetici.id}/durum",
                    headers=yonetici_basliklari,
                    json={"aktif_mi": False},
                )
                beklenen_durum = 409 if etkin_yonetici_sayisi == 0 else 200
                assert son_yonetici_durumu.status_code == beklenen_durum
    finally:
        app.dependency_overrides.pop(get_db_session, None)
        await transaction.rollback()
        await connection.close()
        await engine.dispose()
