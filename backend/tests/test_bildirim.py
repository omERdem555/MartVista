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
    Bildirim,
    Category,
    Kullanici,
    PreparationStation,
    Product,
    Rol,
)
from app.services.bildirim import _alicilari_sec, olaylardan_bildirim_uret
from tests.test_helpers import create_test_table


def test_alicilari_sec_skips_admin_only_and_splits_multi_role() -> None:
    admin_only = "admin-only"
    all_roles_user = "all-roles"
    waiter_only = "waiter-only"

    secilen = _alicilari_sec(
        [
            (admin_only, {"YONETICI"}),
            (
                all_roles_user,
                {"YONETICI", "GARSON", "BAR", "MUTFAK", "KASA", "MUDUR"},
            ),
            (waiter_only, {"GARSON"}),
        ],
        {"GARSON", "KASA", "YONETICI"},
    )

    assert secilen == [
        (all_roles_user, "GARSON"),
        (all_roles_user, "KASA"),
        (waiter_only, "GARSON"),
    ]


@pytest.mark.asyncio
async def test_role_scoped_notifications_and_admin_isolation() -> None:
    engine = create_async_engine(get_settings().database_url, pool_pre_ping=True)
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

            roller = {
                rol.kod: rol
                for rol in (await session.scalars(select(Rol))).all()
            }
            assert set(roller) >= {
                "GARSON",
                "BAR",
                "MUTFAK",
                "KASA",
                "MUDUR",
                "YONETICI",
            }
            bar_station = await session.scalar(
                select(PreparationStation).where(PreparationStation.kod == "BAR")
            )
            kitchen_station = await session.scalar(
                select(PreparationStation).where(
                    PreparationStation.kod == "MUTFAK"
                )
            )
            assert bar_station is not None
            assert kitchen_station is not None

            only_admin = Kullanici(
                kullanici_adi=f"only-admin-{uuid4().hex[:8]}",
                parola_hash="hash",
                ad_soyad="Sadece Admin",
                aktif_mi=True,
                onay_bekliyor=False,
                roller=[roller["YONETICI"]],
            )
            all_role_user = Kullanici(
                kullanici_adi=f"all-roles-{uuid4().hex[:8]}",
                parola_hash="hash",
                ad_soyad="Altı Rol Hesabı",
                aktif_mi=True,
                onay_bekliyor=False,
                roller=[
                    roller["GARSON"],
                    roller["BAR"],
                    roller["MUTFAK"],
                    roller["KASA"],
                    roller["MUDUR"],
                    roller["YONETICI"],
                ],
            )
            masa = create_test_table(f"Bildirim Masa {uuid4().hex[:6]}")
            kategori = Category(ad=f"Bildirim Kat {uuid4().hex[:6]}")
            session.add_all([only_admin, all_role_user, masa, kategori])
            await session.flush()

            bar_urun = Product(
                kategori_id=kategori.id,
                hazirlama_istasyonu_id=bar_station.id,
                ad="Limonata",
                aciklama="Bar ürünü",
                fiyat=Decimal("40.00"),
                aktif_mi=True,
            )
            kitchen_urun = Product(
                kategori_id=kategori.id,
                hazirlama_istasyonu_id=kitchen_station.id,
                ad="Tost",
                aciklama="Mutfak ürünü",
                fiyat=Decimal("80.00"),
                aktif_mi=True,
            )
            session.add_all([bar_urun, kitchen_urun])
            await session.flush()

            admin_token, _ = erisim_tokeni_olustur(only_admin.id)
            all_token, _ = erisim_tokeni_olustur(all_role_user.id)

            async def flush_notifications() -> list[dict]:
                events = list(session.info.pop("realtime_events", []))
                return await olaylardan_bildirim_uret(session, events)

            def auth_headers(token: str, role: str) -> dict[str, str]:
                return {
                    "Authorization": f"Bearer {token}",
                    "X-Aktif-Rol": role,
                }

            transport = ASGITransport(app=app)
            async with AsyncClient(
                transport=transport,
                base_url="http://test",
            ) as client:
                # 1) Masa açma isteği -> GARSON, KASA, MUDUR (YONETICI/BAR/MUTFAK yok)
                qr_resp = await client.post(
                    f"/api/musteri/qr/{masa.qr_token}/oturum"
                )
                assert qr_resp.status_code == 202
                istek_id = qr_resp.json()["istek_id"]
                ws_events = await flush_notifications()
                assert {
                    e["payload"]["alici_rol_kodu"]
                    for e in ws_events
                    if e["user_ids"] == {str(all_role_user.id)}
                } == {"GARSON", "KASA", "MUDUR"}

                onay_resp = await client.post(
                    f"/api/yonetim/masa-acilma-istekleri/{istek_id}/karar",
                    headers=auth_headers(all_token, "GARSON"),
                    json={"karar": "ONAYLA"},
                )
                assert onay_resp.status_code == 200
                await flush_notifications()

                giris_resp = await client.post(
                    f"/api/musteri/qr/{masa.qr_token}/oturum",
                    params={"istek_id": istek_id},
                )
                assert giris_resp.status_code == 201
                musteri_headers = {
                    "X-Musteri-Oturum": giris_resp.json()["musteri_oturumu_anahtari"]
                }

                # 2) Yalnızca BAR ürünü içeren sipariş -> MUTFAK almaz, BAR/KASA/MUDUR alır
                add_bar = await client.post(
                    "/api/musteri/sepet/kalemleri",
                    headers=musteri_headers,
                    json={"urun_id": str(bar_urun.id), "adet": 1},
                )
                assert add_bar.status_code == 201
                bar_order = await client.post(
                    "/api/musteri/sepet/odeme",
                    headers=musteri_headers,
                )
                assert bar_order.status_code == 201
                ws_events = await flush_notifications()
                assert {
                    e["payload"]["alici_rol_kodu"]
                    for e in ws_events
                    if e["user_ids"] == {str(all_role_user.id)}
                } == {"BAR", "KASA", "MUDUR"}

                # 3) Hem BAR hem MUTFAK ürünü içeren sipariş -> ikisi de alır
                await client.post(
                    "/api/musteri/sepet/kalemleri",
                    headers=musteri_headers,
                    json={"urun_id": str(bar_urun.id), "adet": 1},
                )
                await client.post(
                    "/api/musteri/sepet/kalemleri",
                    headers=musteri_headers,
                    json={"urun_id": str(kitchen_urun.id), "adet": 1},
                )
                mixed_order = await client.post(
                    "/api/musteri/sepet/odeme",
                    headers=musteri_headers,
                )
                assert mixed_order.status_code == 201
                mixed_id = mixed_order.json()["id"]
                takip_resp = await client.get(
                    "/api/musteri/siparisler",
                    headers=musteri_headers,
                )
                assert takip_resp.status_code == 200
                mixed_items = next(
                    s["kalemler"]
                    for s in takip_resp.json()
                    if s["id"] == mixed_id
                )
                ws_events = await flush_notifications()
                assert {
                    e["payload"]["alici_rol_kodu"]
                    for e in ws_events
                    if e["user_ids"] == {str(all_role_user.id)}
                } == {"BAR", "MUTFAK", "KASA", "MUDUR"}

                # 4) Değişiklik talebi -> yalnızca GARSON
                change_resp = await client.post(
                    f"/api/musteri/siparisler/{mixed_id}/degisiklik-istekleri",
                    headers=musteri_headers,
                    json={"siparis_kalemi_id": mixed_items[0]["id"], "aciklama": "Buzsuz olsun"},
                )
                assert change_resp.status_code == 201
                ws_events = await flush_notifications()
                assert {
                    e["payload"]["alici_rol_kodu"]
                    for e in ws_events
                    if e["user_ids"] == {str(all_role_user.id)}
                } == {"GARSON"}

                # 5) Ürün hazır (ürün başına) + tüm ürünler hazır (order.ready) + teslim edildi
                bar_item_id = next(
                    item["id"] for item in mixed_items if item["urun_adi"] == "Limonata"
                )
                kitchen_item_id = next(
                    item["id"] for item in mixed_items if item["urun_adi"] == "Tost"
                )
                await client.patch(
                    f"/api/istasyon/siparis-kalemleri/{bar_item_id}/durum",
                    headers=auth_headers(all_token, "BAR"),
                    json={"durum": "HAZIRLANIYOR"},
                )
                await flush_notifications()
                await client.patch(
                    f"/api/istasyon/siparis-kalemleri/{bar_item_id}/durum",
                    headers=auth_headers(all_token, "BAR"),
                    json={"durum": "HAZIR"},
                )
                ws_events = await flush_notifications()
                # İlk ürün hazır -> yalnızca Ürün hazır (order.ready henüz yok)
                assert len([
                    e for e in ws_events if e["user_ids"] == {str(all_role_user.id)}
                ]) == 1

                await client.patch(
                    f"/api/istasyon/siparis-kalemleri/{kitchen_item_id}/durum",
                    headers=auth_headers(all_token, "MUTFAK"),
                    json={"durum": "HAZIRLANIYOR"},
                )
                await flush_notifications()
                await client.patch(
                    f"/api/istasyon/siparis-kalemleri/{kitchen_item_id}/durum",
                    headers=auth_headers(all_token, "MUTFAK"),
                    json={"durum": "HAZIR"},
                )
                ws_events = await flush_notifications()
                # Son ürün hazır -> hem Ürün hazır hem Sipariş hazır (2 GARSON bildirimi)
                garson_events = [
                    e for e in ws_events
                    if e["user_ids"] == {str(all_role_user.id)}
                    and e["payload"]["alici_rol_kodu"] == "GARSON"
                ]
                assert len(garson_events) == 2

                deliver_resp = await client.post(
                    f"/api/garson/siparisler/{mixed_id}/teslim-et",
                    headers=auth_headers(all_token, "GARSON"),
                )
                assert deliver_resp.status_code == 200
                ws_events = await flush_notifications()
                assert [
                    e["payload"]["alici_rol_kodu"]
                    for e in ws_events
                    if e["user_ids"] == {str(all_role_user.id)}
                ] == ["GARSON"]

                # 6) Hesap talebi -> yalnızca KASA ve MUDUR
                bill_resp = await client.post(
                    "/api/musteri/hesap-istegi",
                    headers=musteri_headers,
                )
                assert bill_resp.status_code == 201
                ws_events = await flush_notifications()
                assert {
                    e["payload"]["alici_rol_kodu"]
                    for e in ws_events
                    if e["user_ids"] == {str(all_role_user.id)}
                } == {"KASA", "MUDUR"}

                # 7) Sadece admin hesabına DB'de hiç bildirim yazılmamış olmalı
                only_admin_rows = (
                    await session.scalars(
                        select(Bildirim).where(
                            Bildirim.alici_kullanici_id == only_admin.id
                        )
                    )
                ).all()
                assert only_admin_rows == []

                only_admin_api = await client.get(
                    "/api/bildirimler",
                    headers=auth_headers(admin_token, "YONETICI"),
                )
                assert only_admin_api.status_code == 200
                assert only_admin_api.json() == {
                    "bildirimler": [],
                    "okunmamis_sayisi": 0,
                }

                # 8) Altı rollü hesap: YONETICI ekranı boş; GARSON/KASA/MUTFAK/BAR/MUDUR izole
                admin_view = await client.get(
                    "/api/bildirimler",
                    headers=auth_headers(all_token, "YONETICI"),
                )
                assert admin_view.status_code == 200
                assert admin_view.json() == {
                    "bildirimler": [],
                    "okunmamis_sayisi": 0,
                }

                garson_view = await client.get(
                    "/api/bildirimler",
                    headers=auth_headers(all_token, "GARSON"),
                )
                kasa_view = await client.get(
                    "/api/bildirimler",
                    headers=auth_headers(all_token, "KASA"),
                )
                mutfak_view = await client.get(
                    "/api/bildirimler",
                    headers=auth_headers(all_token, "MUTFAK"),
                )
                bar_view = await client.get(
                    "/api/bildirimler",
                    headers=auth_headers(all_token, "BAR"),
                )
                mudur_view = await client.get(
                    "/api/bildirimler",
                    headers=auth_headers(all_token, "MUDUR"),
                )

                garson_basliklar = [
                    b["baslik"] for b in garson_view.json()["bildirimler"]
                ]
                assert garson_basliklar.count("Ürün hazır") == 2
                assert garson_basliklar.count("Sipariş hazır") == 1
                assert garson_basliklar.count("Sipariş teslim edildi") == 1
                assert garson_basliklar.count("Sipariş değişiklik talebi") == 1
                assert garson_basliklar.count("Masa açma isteği") == 1
                assert all(
                    b["alici_rol_kodu"] == "GARSON"
                    for b in garson_view.json()["bildirimler"]
                )

                assert [
                    b["olay_turu"] for b in mutfak_view.json()["bildirimler"]
                ] == ["order.created"]
                assert len(bar_view.json()["bildirimler"]) == 2
                assert any(
                    b["olay_turu"] == "bill.requested"
                    for b in kasa_view.json()["bildirimler"]
                )
                assert not any(
                    b["olay_turu"] == "order.ready"
                    for b in kasa_view.json()["bildirimler"]
                )
                assert any(
                    b["olay_turu"] == "bill.requested"
                    for b in mudur_view.json()["bildirimler"]
                )

                # Rol bazlı okundu işaretleme izolasyonu
                kasa_ilk_id = kasa_view.json()["bildirimler"][0]["id"]
                cross_role_read = await client.post(
                    f"/api/bildirimler/{kasa_ilk_id}/okundu",
                    headers=auth_headers(all_token, "GARSON"),
                )
                assert cross_role_read.status_code == 404

                garson_read_all = await client.post(
                    "/api/bildirimler/okunmamis/okundu",
                    headers=auth_headers(all_token, "GARSON"),
                )
                assert garson_read_all.status_code == 200
                assert garson_read_all.json()["guncellenen"] == 6

                garson_after = await client.get(
                    "/api/bildirimler",
                    headers=auth_headers(all_token, "GARSON"),
                )
                kasa_after = await client.get(
                    "/api/bildirimler",
                    headers=auth_headers(all_token, "KASA"),
                )
                assert garson_after.json()["okunmamis_sayisi"] == 0
                assert kasa_after.json()["okunmamis_sayisi"] == len(
                    kasa_view.json()["bildirimler"]
                )
    finally:
        app.dependency_overrides.pop(get_db_session, None)
        await transaction.rollback()
        await connection.close()
        await engine.dispose()
