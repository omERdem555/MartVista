import hashlib
from decimal import Decimal
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.core.guvenlik import erisim_tokeni_olustur
from app.db.session import get_db_session
from app.main import app
from app.models import (
    Category,
    Kullanici,
    MusteriOturumu,
    Order,
    OrderItem,
    Rol,
    SiparisKalemSecenegi,
    Product,
    Table,
    UrunSecenegi,
)
from tests.test_helpers import get_test_station


@pytest.mark.asyncio
async def test_qr_musteri_akisi_ve_personel_onayi() -> None:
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
            garson_rolu = await session.scalar(
                select(Rol).where(Rol.kod == "GARSON")
            )
            station = await get_test_station(session)
            assert garson_rolu is not None
            assert station is not None

            garson = Kullanici(
                kullanici_adi=f"qr-test-{uuid4().hex[:12]}",
                ad_soyad="QR Akış Testi",
                parola_hash="kullanilmaz",
                roller=[garson_rolu],
            )
            masa = Table(
                numara=(uuid4().int % 2_000_000_000) + 10,
                ad=f"QR Test Masası {uuid4().hex[:6]}",
                kapasite=4,
                aktif_mi=True,
            )
            kategori = Category(ad=f"QR Test Kategorisi {uuid4().hex[:6]}")
            session.add_all([garson, masa, kategori])
            await session.flush()

            urun = Product(
                kategori_id=kategori.id,
                hazirlama_istasyonu_id=station.id,
                ad=f"QR Test Ürünü {uuid4().hex[:6]}",
                aciklama="Müşteri akışı test ürünü",
                fiyat=Decimal("12.00"),
                aktif_mi=True,
            )
            session.add(urun)
            await session.flush()
            secenek = UrunSecenegi(
                urun_id=urun.id,
                ad="Ekstra",
                ek_fiyat=Decimal("2.50"),
                aktif_mi=True,
            )
            session.add(secenek)
            await session.flush()

            async def override_get_db_session():
                yield session

            app.dependency_overrides[get_db_session] = override_get_db_session
            tasima = ASGITransport(app=app)
            musteri_basliklari: dict[str, str] = {}
            garson_basliklari = {
                "Authorization": (
                    f"Bearer {erisim_tokeni_olustur(garson.id)[0]}"
                )
            }

            async with AsyncClient(
                transport=tasima,
                base_url="http://test",
            ) as client:
                kimliksiz_istekler = await client.get(
                    "/api/yonetim/masa-acilma-istekleri",
                )
                assert kimliksiz_istekler.status_code == 401

                gecersiz_qr = await client.post(
                    "/api/musteri/qr/gecersiz/oturum",
                )
                assert gecersiz_qr.status_code == 404

                masa_numarasiyla_giris = await client.post(
                    f"/api/musteri/qr/masa{masa.numara}/oturum",
                )
                assert masa_numarasiyla_giris.status_code == 404

                uuid_ile_giris = await client.post(
                    f"/api/musteri/masalar/{masa.id}/oturum",
                )
                assert uuid_ile_giris.status_code == 404

                qr_girisi = await client.post(
                    f"/api/musteri/qr/{masa.qr_token}/oturum",
                )
                assert qr_girisi.status_code == 202
                istek_id = qr_girisi.json()["istek_id"]
                yinelenen_istek = await client.post(
                    f"/api/musteri/qr/{masa.qr_token}/oturum",
                )
                assert yinelenen_istek.status_code == 202
                assert yinelenen_istek.json()["istek_id"] == istek_id

                bekleyenler = await client.get(
                    "/api/yonetim/masa-acilma-istekleri",
                    headers=garson_basliklari,
                )
                assert bekleyenler.status_code == 200
                assert bekleyenler.json()[0]["id"] == istek_id

                onay = await client.post(
                    f"/api/yonetim/masa-acilma-istekleri/{istek_id}/karar",
                    headers=garson_basliklari,
                    json={"karar": "ONAYLA"},
                )
                assert onay.status_code == 200
                assert onay.json()["durum"] == "ONAYLANDI"

                istek_durumu = await client.get(
                    f"/api/musteri/masa-acilma-istekleri/{istek_id}",
                )
                assert istek_durumu.status_code == 200
                assert istek_durumu.json()["durum"] == "ONAYLANDI"

                giris = await client.post(
                    f"/api/musteri/qr/{masa.qr_token}/oturum",
                    params={"istek_id": istek_id},
                )
                assert giris.status_code == 201
                musteri_anahtari = giris.json()["musteri_oturumu_anahtari"]
                musteri_basliklari = {
                    "X-Musteri-Oturum": musteri_anahtari,
                }

                musteri_oturumu = await session.scalar(
                    select(MusteriOturumu).where(
                        MusteriOturumu.oturum_anahtari_hash
                        == hashlib.sha256(
                            musteri_anahtari.encode("utf-8")
                        ).hexdigest()
                    )
                )
                assert musteri_oturumu is not None
                assert musteri_oturumu.personel_onayli_mi is True
                musteri_oturumu.personel_onayli_mi = False
                await session.flush()
                onaysiz_eski_oturum = await client.get(
                    "/api/musteri/oturum",
                    headers=musteri_basliklari,
                )
                assert onaysiz_eski_oturum.status_code == 401
                musteri_oturumu.personel_onayli_mi = True
                await session.flush()

                kullanilmis_onay = await client.post(
                    f"/api/musteri/qr/{masa.qr_token}/oturum",
                    params={"istek_id": istek_id},
                )
                assert kullanilmis_onay.status_code == 409
                kullanilan_istek = await client.get(
                    f"/api/musteri/masa-acilma-istekleri/{istek_id}",
                )
                assert kullanilan_istek.json()["durum"] == "OTURUM_ACILDI"
                yeni_qr_istegi = await client.post(
                    f"/api/musteri/qr/{masa.qr_token}/oturum",
                )
                assert yeni_qr_istegi.status_code == 202
                assert yeni_qr_istegi.json()["istek_id"] != istek_id

                menu = await client.get(
                    f"/api/musteri/kategoriler/{kategori.id}/urunler",
                )
                assert menu.status_code == 200
                assert menu.json()[0]["id"] == str(urun.id)

                sepete_ekle = await client.post(
                    "/api/musteri/sepet/kalemleri",
                    headers=musteri_basliklari,
                    json={
                        "urun_id": str(urun.id),
                        "adet": 2,
                        "urun_secenegi_idleri": [str(secenek.id)],
                    },
                )
                assert sepete_ekle.status_code == 201
                assert Decimal(sepete_ekle.json()["toplam"]) == Decimal("29.00")

                siparis_cevabi = await client.post(
                    "/api/musteri/sepet/odeme",
                    headers=musteri_basliklari,
                )
                assert siparis_cevabi.status_code == 201
                siparis_id = siparis_cevabi.json()["id"]

                takip = await client.get(
                    "/api/musteri/siparisler",
                    headers=musteri_basliklari,
                )
                assert takip.status_code == 200
                assert takip.json()[0]["id"] == siparis_id
                assert (
                    takip.json()[0]["kalemler"][0]["secenekler"][0]["ad"]
                    == "Ekstra"
                )

                yetkisiz_eski_odeme = await client.post(
                    f"/api/siparisler/sepetten/{uuid4()}",
                )
                assert yetkisiz_eski_odeme.status_code == 401

            siparis = await session.get(Order, siparis_id)
            assert siparis is not None
            assert siparis.musteri_oturum_id is not None
            kalem = await session.scalar(
                select(OrderItem).where(OrderItem.siparis_id == siparis.id)
            )
            assert kalem is not None
            secenek_anlik_goruntusu = await session.scalar(
                select(SiparisKalemSecenegi).where(
                    SiparisKalemSecenegi.siparis_kalem_id == kalem.id
                )
            )
            assert secenek_anlik_goruntusu is not None
            assert secenek_anlik_goruntusu.secenek_adi == "Ekstra"
            assert secenek_anlik_goruntusu.ek_fiyat == Decimal("2.50")
    finally:
        app.dependency_overrides.pop(get_db_session, None)
        await transaction.rollback()
        await connection.close()
        await engine.dispose()
