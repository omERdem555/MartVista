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
            assert bar_istasyonu is not None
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
                mudur_okuma_yollari = (
                    "/api/kullanicilar",
                    "/api/yonetim/kategoriler",
                    "/api/yonetim/urunler",
                    "/api/yonetim/urun-secenekleri",
                    "/api/yonetim/hazirlama-istasyonlari",
                    "/api/yonetim/masalar",
                    "/api/yonetim/roller",
                )
                for yol in mudur_okuma_yollari:
                    yanit = await client.get(
                        yol,
                        headers=mudur_basliklari,
                    )
                    assert yanit.status_code == 200, yol
                mudur_qr_baglantilari = await client.get(
                    "/api/yonetim/masalar/qr-linkleri",
                    headers=mudur_basliklari,
                )
                assert mudur_qr_baglantilari.status_code == 403

                deneme_id = str(uuid4())
                mudur_yazma_istekleri = (
                    (
                        "post",
                        "/api/yonetim/kategoriler",
                        {"ad": "Müdür tarafından ekleme"},
                    ),
                    (
                        "post",
                        "/api/yonetim/urunler",
                        {
                            "kategori_id": deneme_id,
                            "hazirlama_istasyonu_id": deneme_id,
                            "ad": "Yetkisiz",
                            "fiyat": "1.00",
                        },
                    ),
                    (
                        "post",
                        "/api/yonetim/urun-secenekleri",
                        {
                            "urun_id": deneme_id,
                            "ad": "Yetkisiz",
                        },
                    ),
                    (
                        "post",
                        "/api/yonetim/hazirlama-istasyonlari",
                        {"kod": "BAR", "ad": "Yetkisiz"},
                    ),
                    (
                        "post",
                        "/api/yonetim/masalar",
                        {
                            "numara": 987654321,
                            "ad": "Yetkisiz",
                            "kapasite": 2,
                        },
                    ),
                    (
                        "patch",
                        "/api/yonetim/roller/GARSON/durum",
                        {"aktif_mi": False},
                    ),
                    (
                        "post",
                        "/api/kullanicilar",
                        {
                            "kullanici_adi": "mudur-yetkisiz",
                            "ad_soyad": "Yetkisiz",
                            "parola": "Yetkisiz-Parola-123!",
                            "rol_kodlari": ["GARSON"],
                        },
                    ),
                    (
                        "put",
                        f"/api/kullanicilar/{deneme_id}/roller",
                        {"rol_kodlari": ["GARSON"]},
                    ),
                    (
                        "patch",
                        f"/api/yonetim/kullanicilar/{deneme_id}/durum",
                        {"aktif_mi": False},
                    ),
                )
                for yontem, yol, veri in mudur_yazma_istekleri:
                    yanit = await client.request(
                        yontem,
                        yol,
                        headers=mudur_basliklari,
                        json=veri,
                    )
                    assert yanit.status_code == 403, (yontem, yol)

                istasyon_adini_degistir_mudur = await client.patch(
                    f"/api/yonetim/hazirlama-istasyonlari/{bar_istasyonu.id}",
                    headers=mudur_basliklari,
                    json={"ad": "Yetkisiz istasyon adı"},
                )
                assert istasyon_adini_degistir_mudur.status_code == 403

                kategori_cevabi = await client.post(
                    "/api/yonetim/kategoriler",
                    headers=yonetici_basliklari,
                    json={
                        "ad": "Yönetim Test Kategorisi",
                        "sira": 7,
                    },
                )
                assert kategori_cevabi.status_code == 201
                kategori_id = kategori_cevabi.json()["id"]
                assert kategori_cevabi.json()["sira"] == 7

                ikinci_kategori = await client.post(
                    "/api/yonetim/kategoriler",
                    headers=yonetici_basliklari,
                    json={
                        "ad": "Yönetim Sıralama Testi",
                        "sira": 2,
                    },
                )
                assert ikinci_kategori.status_code == 201
                kategori_listesi = await client.get(
                    "/api/yonetim/kategoriler",
                    headers=yonetici_basliklari,
                )
                siralananlar = [
                    kategori["id"]
                    for kategori in kategori_listesi.json()
                    if kategori["id"] in {
                        kategori_id,
                        ikinci_kategori.json()["id"],
                    }
                ]
                assert siralananlar == [
                    ikinci_kategori.json()["id"],
                    kategori_id,
                ]

                kategori_guncelle = await client.patch(
                    f"/api/yonetim/kategoriler/{kategori_id}",
                    headers=yonetici_basliklari,
                    json={"sira": 1},
                )
                assert kategori_guncelle.status_code == 200
                assert kategori_guncelle.json()["sira"] == 1

                istasyon_guncelle = await client.patch(
                    f"/api/yonetim/hazirlama-istasyonlari/{bar_istasyonu.id}",
                    headers=yonetici_basliklari,
                    json={"ad": "Yönetim Test Bar"},
                )
                assert istasyon_guncelle.status_code == 200
                assert istasyon_guncelle.json()["ad"] == "Yönetim Test Bar"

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

                secenek_cevabi = await client.post(
                    "/api/yonetim/urun-secenekleri",
                    headers=yonetici_basliklari,
                    json={
                        "urun_id": urun_id,
                        "ad": "Ekstra peynir",
                        "ek_fiyat": "2.50",
                    },
                )
                assert secenek_cevabi.status_code == 201
                secenek_id = secenek_cevabi.json()["id"]
                secenek_guncelle = await client.patch(
                    f"/api/yonetim/urun-secenekleri/{secenek_id}",
                    headers=yonetici_basliklari,
                    json={"ek_fiyat": "3.00"},
                )
                assert secenek_guncelle.status_code == 200
                assert secenek_guncelle.json()["ek_fiyat"] == "3.00"
                secenek_arsivle = await client.delete(
                    f"/api/yonetim/urun-secenekleri/{secenek_id}",
                    headers=yonetici_basliklari,
                )
                assert secenek_arsivle.status_code == 204

                garson_rolunu_kapat = await client.patch(
                    "/api/yonetim/roller/GARSON/durum",
                    headers=yonetici_basliklari,
                    json={"aktif_mi": False},
                )
                assert garson_rolunu_kapat.status_code == 200
                assert garson_rolunu_kapat.json()["aktif_mi"] is False
                garson_rolunu_ac = await client.patch(
                    "/api/yonetim/roller/GARSON/durum",
                    headers=yonetici_basliklari,
                    json={"aktif_mi": True},
                )
                assert garson_rolunu_ac.status_code == 200
                yonetici_rolunu_kapat = await client.patch(
                    "/api/yonetim/roller/YONETICI/durum",
                    headers=yonetici_basliklari,
                    json={"aktif_mi": False},
                )
                assert yonetici_rolunu_kapat.status_code == 409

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
                        "bolge": "Teras",
                        "kapasite": 4,
                    },
                )
                assert masa_cevabi.status_code == 201
                assert masa_cevabi.json()["bolge"] == "Teras"
                masa_id = masa_cevabi.json()["id"]
                assert "qr_token" not in masa_cevabi.json()
                masa_qr_baglantilari = await client.get(
                    "/api/yonetim/masalar/qr-linkleri",
                    headers=yonetici_basliklari,
                )
                assert masa_qr_baglantilari.status_code == 200
                masa_qr = next(
                    item
                    for item in masa_qr_baglantilari.json()
                    if item["masa_id"] == masa_id
                )
                assert len(masa_qr["qr_token"]) >= 32
                masa_etkinlestir = await client.patch(
                    f"/api/yonetim/masalar/{masa_id}",
                    headers=yonetici_basliklari,
                    json={"aktif_mi": True},
                )
                assert masa_etkinlestir.status_code == 200
                assert masa_etkinlestir.json()["aktif_mi"] is True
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

                masa_bolgesini_duzenle = await client.patch(
                    f"/api/yonetim/masalar/{masa_id}",
                    headers=yonetici_basliklari,
                    json={"bolge": "Bahçe"},
                )
                assert masa_bolgesini_duzenle.status_code == 200
                assert masa_bolgesini_duzenle.json()["bolge"] == "Bahçe"

                arsivlenecek_masa = await client.post(
                    "/api/yonetim/masalar",
                    headers=yonetici_basliklari,
                    json={
                        "numara": (uuid4().int % 2_000_000_000) + 10,
                        "ad": "Arşiv Test Masası",
                        "kapasite": 2,
                    },
                )
                assert arsivlenecek_masa.status_code == 201
                masa_arsivle = await client.delete(
                    f"/api/yonetim/masalar/{arsivlenecek_masa.json()['id']}",
                    headers=yonetici_basliklari,
                )
                assert masa_arsivle.status_code == 204

                yeni_personel = await client.post(
                    "/api/kullanicilar",
                    headers=yonetici_basliklari,
                    json={
                        "kullanici_adi": f"faz7-personel-{uuid4().hex[:8]}",
                        "ad_soyad": "Faz 7 Test Personeli",
                        "parola": "Faz7-Personel-Parolasi-1!",
                        "rol_kodlari": ["GARSON"],
                    },
                )
                assert yeni_personel.status_code == 201
                personel_id = yeni_personel.json()["id"]
                rol_atama = await client.put(
                    f"/api/kullanicilar/{personel_id}/roller",
                    headers=yonetici_basliklari,
                    json={"rol_kodlari": ["BAR"]},
                )
                assert rol_atama.status_code == 200
                assert rol_atama.json()["roller"][0]["kod"] == "BAR"
                personel_pasiflestir = await client.patch(
                    f"/api/yonetim/kullanicilar/{personel_id}/durum",
                    headers=yonetici_basliklari,
                    json={"aktif_mi": False},
                )
                assert personel_pasiflestir.status_code == 200
                assert personel_pasiflestir.json()["aktif_mi"] is False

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
