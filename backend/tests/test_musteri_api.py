import hashlib
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.core.guvenlik import erisim_tokeni_olustur
from app.db.session import get_db_session
from app.main import app
from app.models import (
    Cart,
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
            kasa_rolu = await session.scalar(
                select(Rol).where(Rol.kod == "KASA")
            )
            station = await get_test_station(session)
            assert garson_rolu is not None
            assert kasa_rolu is not None
            assert station is not None

            garson = Kullanici(
                kullanici_adi=f"qr-test-{uuid4().hex[:12]}",
                ad_soyad="QR Akış Testi",
                parola_hash="kullanilmaz",
                roller=[garson_rolu],
            )
            kasiyer = Kullanici(
                kullanici_adi=f"qr-kasa-test-{uuid4().hex[:12]}",
                ad_soyad="QR Kasa Akış Testi",
                parola_hash="kullanilmaz",
                roller=[kasa_rolu],
            )
            masa = Table(
                numara=(uuid4().int % 2_000_000_000) + 10,
                ad=f"QR Test Masası {uuid4().hex[:6]}",
                kapasite=4,
                aktif_mi=True,
            )
            kategori = Category(ad=f"QR Test Kategorisi {uuid4().hex[:6]}")
            session.add_all([garson, kasiyer, masa, kategori])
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
            kasa_basliklari = {
                "Authorization": (
                    f"Bearer {erisim_tokeni_olustur(kasiyer.id)[0]}"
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
                assert any(
                    bekleyen["id"] == istek_id
                    for bekleyen in bekleyenler.json()
                )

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
                mevcut_sepet = await session.scalar(
                    select(Cart).where(
                        Cart.musteri_oturum_id == musteri_oturumu.id
                    )
                )
                assert mevcut_sepet is not None
                await session.delete(mevcut_sepet)
                await session.flush()
                acik_musteri_oturumu = await client.get(
                    "/api/musteri/oturum",
                    headers=musteri_basliklari,
                )
                assert acik_musteri_oturumu.status_code == 200
                assert acik_musteri_oturumu.json()["hesap_istendi"] is False
                assert Decimal(acik_musteri_oturumu.json()["masa_toplami"]) == 0
                assert Decimal(acik_musteri_oturumu.json()["kalan_tutar"]) == 0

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
                ilk_sepet_id = sepete_ekle.json()["sepet_id"]

                siparis_cevabi = await client.post(
                    "/api/musteri/sepet/odeme",
                    headers=musteri_basliklari,
                )
                assert siparis_cevabi.status_code == 201
                siparis_id = siparis_cevabi.json()["id"]

                sonraki_sepet_kalemi = await client.post(
                    "/api/musteri/sepet/kalemleri",
                    headers=musteri_basliklari,
                    json={"urun_id": str(urun.id), "adet": 1},
                )
                assert sonraki_sepet_kalemi.status_code == 201
                assert sonraki_sepet_kalemi.json()["durum"] == "AKTIF"
                assert sonraki_sepet_kalemi.json()["sepet_id"] != ilk_sepet_id
                assert len(sonraki_sepet_kalemi.json()["kalemler"]) == 1

                ikinci_siparis_cevabi = await client.post(
                    "/api/musteri/sepet/odeme",
                    headers=musteri_basliklari,
                )
                assert ikinci_siparis_cevabi.status_code == 201
                ikinci_sepet_kalemi = await client.post(
                    "/api/musteri/sepet/kalemleri",
                    headers=musteri_basliklari,
                    json={"urun_id": str(urun.id), "adet": 1},
                )
                assert ikinci_sepet_kalemi.status_code == 201
                assert (
                    ikinci_sepet_kalemi.json()["sepet_id"]
                    != sonraki_sepet_kalemi.json()["sepet_id"]
                )

                takip = await client.get(
                    "/api/musteri/siparisler",
                    headers=musteri_basliklari,
                )
                assert takip.status_code == 200
                ilk_siparis_takibi = next(
                    siparis
                    for siparis in takip.json()
                    if siparis["id"] == siparis_id
                )
                assert (
                    ilk_siparis_takibi["kalemler"][0]["secenekler"][0]["ad"]
                    == "Ekstra"
                )
                assert Decimal(ilk_siparis_takibi["toplam"]) == Decimal("29.00")
                assert Decimal(
                    ilk_siparis_takibi["kalemler"][0]["satir_toplami"]
                ) == Decimal("29.00")

                garson_masalari = await client.get(
                    "/api/garson/masalar",
                    headers=garson_basliklari,
                )
                assert garson_masalari.status_code == 200
                kasa_garson_erisim_yok = await client.get(
                    "/api/garson/masalar",
                    headers=kasa_basliklari,
                )
                assert kasa_garson_erisim_yok.status_code == 403
                garson_masasi = next(
                    masa_sonucu
                    for masa_sonucu in garson_masalari.json()
                    if masa_sonucu["masa_id"] == str(masa.id)
                )
                manuel_siparis = await client.post(
                    (
                        "/api/garson/oturumlar/"
                        f"{garson_masasi['masa_oturumu_id']}/siparisler"
                    ),
                    headers=garson_basliklari,
                    json={
                        "kalemler": [{
                            "urun_id": str(urun.id),
                            "adet": 1,
                            "urun_secenegi_idleri": [str(secenek.id)],
                        }],
                    },
                )
                assert manuel_siparis.status_code == 201
                assert manuel_siparis.json()["kaynak"] == "GARSON"
                assert Decimal(manuel_siparis.json()["toplam"]) == Decimal("14.50")
                manuel_siparis_id = manuel_siparis.json()["id"]
                masa_detayi = await client.get(
                    f"/api/garson/oturumlar/{garson_masasi['masa_oturumu_id']}",
                    headers=garson_basliklari,
                )
                assert masa_detayi.status_code == 200
                assert any(
                    siparis["id"] == manuel_siparis_id
                    for siparis in masa_detayi.json()["siparisler"]
                )

                degisiklik_istegi = await client.post(
                    f"/api/musteri/siparisler/{siparis_id}/degisiklik-istekleri",
                    headers=musteri_basliklari,
                    json={"aciklama": "Üründen bir adet olsun."},
                )
                assert degisiklik_istegi.status_code == 201
                yinelenen_degisiklik_istegi = await client.post(
                    f"/api/musteri/siparisler/{siparis_id}/degisiklik-istekleri",
                    headers=musteri_basliklari,
                    json={"aciklama": "Üründen bir adet olsun."},
                )
                assert yinelenen_degisiklik_istegi.status_code == 201
                assert (
                    yinelenen_degisiklik_istegi.json()["id"]
                    == degisiklik_istegi.json()["id"]
                )
                garson_degisiklik_istekleri = await client.get(
                    "/api/garson/degisiklik-istekleri",
                    headers=garson_basliklari,
                )
                assert any(
                    istek["id"] == degisiklik_istegi.json()["id"]
                    for istek in garson_degisiklik_istekleri.json()
                )
                degisiklik_karari = await client.post(
                    (
                        "/api/garson/degisiklik-istekleri/"
                        f"{degisiklik_istegi.json()['id']}/karar"
                    ),
                    headers=garson_basliklari,
                    json={"karar": "KABUL_ET"},
                )
                assert degisiklik_karari.status_code == 204
                degistirilmis_siparis = await client.put(
                    f"/api/garson/siparisler/{siparis_id}",
                    headers=garson_basliklari,
                    json={
                        "kalemler": [{
                            "urun_id": str(urun.id),
                            "adet": 1,
                            "urun_secenegi_idleri": [str(secenek.id)],
                        }],
                    },
                )
                assert degistirilmis_siparis.status_code == 200
                assert Decimal(degistirilmis_siparis.json()["toplam"]) == Decimal("14.50")
                assert sum(
                    kalem["durum"] == "IPTAL"
                    for kalem in degistirilmis_siparis.json()["kalemler"]
                ) == 1

                hazira_alinan_siparis = await session.get(
                    Order,
                    UUID(manuel_siparis_id),
                )
                assert hazira_alinan_siparis is not None
                hazira_alinan_siparis.durum = "HAZIR"
                hazira_alinan_siparis.kalemler[0].durum = "HAZIR"
                await session.flush()
                teslim_edilen_siparis = await client.post(
                    f"/api/garson/siparisler/{manuel_siparis_id}/teslim-et",
                    headers=garson_basliklari,
                )
                assert teslim_edilen_siparis.status_code == 200
                assert teslim_edilen_siparis.json()["durum"] == "TESLIM_EDILDI"
                duzenleme_sonrasi_hazir = await client.put(
                    f"/api/garson/siparisler/{manuel_siparis_id}",
                    headers=garson_basliklari,
                    json={"kalemler": [{
                        "urun_id": str(urun.id),
                        "adet": 1,
                    }]},
                )
                assert duzenleme_sonrasi_hazir.status_code == 409

                iptal_siparisi = await client.post(
                    (
                        "/api/garson/oturumlar/"
                        f"{garson_masasi['masa_oturumu_id']}/siparisler"
                    ),
                    headers=garson_basliklari,
                    json={"kalemler": [{
                        "urun_id": str(urun.id),
                        "adet": 1,
                    }]},
                )
                assert iptal_siparisi.status_code == 201
                iptal_cevabi = await client.delete(
                    f"/api/garson/siparisler/{iptal_siparisi.json()['id']}",
                    headers=garson_basliklari,
                )
                assert iptal_cevabi.status_code == 204

                hesap_istegi = await client.post(
                    "/api/musteri/hesap-istegi",
                    headers=musteri_basliklari,
                )
                assert hesap_istegi.status_code == 201
                assert Decimal(hesap_istegi.json()["masa_toplami"]) > 0
                assert Decimal(hesap_istegi.json()["kalan_tutar"]) == Decimal(
                    hesap_istegi.json()["masa_toplami"]
                )
                yinelenen_hesap_istegi = await client.post(
                    "/api/musteri/hesap-istegi",
                    headers=musteri_basliklari,
                )
                assert yinelenen_hesap_istegi.status_code == 201
                assert (
                    yinelenen_hesap_istegi.json()["id"]
                    == hesap_istegi.json()["id"]
                )
                musteri_oturumundaki_istek = await client.get(
                    "/api/musteri/oturum",
                    headers=musteri_basliklari,
                )
                assert musteri_oturumundaki_istek.json()["hesap_istendi"] is True
                assert (
                    musteri_oturumundaki_istek.json()["masa_toplami"]
                    == hesap_istegi.json()["masa_toplami"]
                )

                kasa_hesap_istekleri = await client.get(
                    "/api/kasa/hesap-istekleri",
                    headers=kasa_basliklari,
                )
                assert kasa_hesap_istekleri.status_code == 200
                kasadaki_istek = next(
                    (
                        istek
                        for istek in kasa_hesap_istekleri.json()
                        if istek["id"] == hesap_istegi.json()["id"]
                    ),
                    None,
                )
                assert kasadaki_istek is not None

                tahsilat = await client.post(
                    (
                        "/api/kasa/oturumlar/"
                        f"{kasadaki_istek['masa_oturumu_id']}/tahsilatlar"
                    ),
                    headers=kasa_basliklari,
                    json={
                        "tutar": "1.00",
                        "yontem": "NAKIT",
                        "hesap_istegi_id": hesap_istegi.json()["id"],
                    },
                )
                assert tahsilat.status_code == 201
                assert Decimal(tahsilat.json()["tutar"]) == Decimal("1.00")
                assert tahsilat.json()["masa_kapandi"] is False
                tahsilat_olayi = next(
                    event for event in reversed(session.info.get("realtime_events", []))
                    if event["event"] == "payment.recorded"
                )
                assert tahsilat_olayi["payload"]["paid_amount"] == "1.00"
                assert tahsilat_olayi["payload"]["remaining_amount"] == str(
                    tahsilat.json()["kalan_tutar"]
                )

                kasa_hesap_istekleri = await client.get(
                    "/api/kasa/hesap-istekleri",
                    headers=kasa_basliklari,
                )
                assert any(
                    istek["id"] == hesap_istegi.json()["id"]
                    for istek in kasa_hesap_istekleri.json()
                )
                musteri_oturumu_ara_tahsilat = await client.get(
                    "/api/musteri/oturum",
                    headers=musteri_basliklari,
                )
                assert (
                    musteri_oturumu_ara_tahsilat.json()["hesap_istendi"]
                    is True
                )
                yinelenen_istek_ara_tahsilat = await client.post(
                    "/api/musteri/hesap-istegi",
                    headers=musteri_basliklari,
                )
                assert yinelenen_istek_ara_tahsilat.status_code == 201
                assert (
                    yinelenen_istek_ara_tahsilat.json()["id"]
                    == hesap_istegi.json()["id"]
                )

                acik_masalar = await client.get(
                    "/api/kasa/masalar",
                    headers=kasa_basliklari,
                )
                kalan_masa = next(
                    masa_acik
                    for masa_acik in acik_masalar.json()
                    if masa_acik["masa_oturumu_id"]
                    == kasadaki_istek["masa_oturumu_id"]
                )
                kart_tahsilati = await client.post(
                    (
                        "/api/kasa/oturumlar/"
                        f"{kasadaki_istek['masa_oturumu_id']}/tahsilatlar"
                    ),
                    headers=kasa_basliklari,
                    json={
                        "tutar": kalan_masa["kalan_tutar"],
                        "yontem": "KART",
                        "hesap_istegi_id": hesap_istegi.json()["id"],
                    },
                )
                assert kart_tahsilati.status_code == 201
                assert kart_tahsilati.json()["masa_kapandi"] is True
                assert Decimal(kart_tahsilati.json()["kalan_tutar"]) == Decimal("0")
                tamamlanan_istekler = await client.get(
                    "/api/kasa/hesap-istekleri",
                    headers=kasa_basliklari,
                )
                assert not any(
                    istek["id"] == hesap_istegi.json()["id"]
                    for istek in tamamlanan_istekler.json()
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
