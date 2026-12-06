from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    Bildirim,
    Kullanici,
    Masa,
    MasaOturumu,
    OrderItem,
    PreparationStation,
    Rol,
)


def _bildirim_tanimi(olay: dict[str, Any]) -> tuple[set[str], str, str, str, UUID | None] | None:
    olay_turu = olay["event"]
    payload = olay.get("payload") or {}
    masa = payload.get("masa_numarasi")
    masa_eki = f"Masa {masa}" if masa is not None else "Masa operasyonu"
    siparis_id = payload.get("order_id")
    siparis_eki = f"Sipariş #{str(siparis_id)[:8].upper()}" if siparis_id else "Sipariş"

    if olay_turu == "order.created":
        qr_siparisi = payload.get("source") == "QR"
        hedefler = {"MUDUR", "KASA"}
        hedefler.update(
            istasyon
            for istasyon in payload.get("_istasyon_kodlari", [])
            if istasyon in {"BAR", "MUTFAK"}
        )
        baslik = "Yeni QR siparişi" if qr_siparisi else "Yeni garson siparişi"
        mesaj = f"{masa_eki} · {siparis_eki} oluşturuldu."
        return hedefler, baslik, mesaj, "SIPARIS", _uuid(siparis_id)

    if olay_turu == "order.cancelled":
        return (
            set(),
            "Sipariş iptal edildi",
            f"{masa_eki} · {siparis_eki} iptal edildi.",
            "SIPARIS",
            _uuid(siparis_id),
        )

    if olay_turu == "order.item.status_changed" and payload.get("status") == "HAZIR":
        urun = payload.get("product_name") or "Sipariş ürünü"
        return (
            {"GARSON"},
            "Ürün hazır",
            f"{masa_eki} · {urun} servise hazır.",
            "SIPARIS_KALEMI",
            _uuid(payload.get("order_item_id")),
        )

    if olay_turu == "order.delivered":
        return (
            {"GARSON"},
            "Sipariş teslim edildi",
            f"{masa_eki} · {siparis_eki} müşteriye teslim edildi.",
            "SIPARIS",
            _uuid(siparis_id),
        )

    if olay_turu == "order.ready":
        return (
            {"GARSON"},
            "Sipariş hazır",
            f"{masa_eki} · {siparis_eki} içindeki tüm ürünler hazır.",
            "SIPARIS",
            _uuid(siparis_id),
        )

    if olay_turu == "order.change_request.created":
        return (
            {"GARSON"},
            "Sipariş değişiklik talebi",
            f"{masa_eki} · {siparis_eki} için müşteri değişiklik talebi gönderdi.",
            "DEGISIKLIK_ISTEGI",
            _uuid(payload.get("request_id")),
        )

    if olay_turu == "bill.requested":
        return (
            {"KASA", "MUDUR"},
            "Hesap talebi",
            f"{masa_eki} hesap istiyor.",
            "HESAP_ISTEGI",
            _uuid(payload.get("request_id")),
        )

    if olay_turu == "payment.recorded":
        amount = payload.get("paid_amount") or payload.get("amount")
        detail = f" {amount} tutarında ödeme kaydedildi." if amount else " Ödeme kaydedildi."
        return (
            set(),
            "Ödeme kaydedildi",
            f"{masa_eki}.{detail}",
            "ODEME",
            _uuid(payload.get("payment_id")),
        )

    if olay_turu in {"payment.refunded", "refund.recorded"}:
        return (
            set(),
            "Ödeme iade edildi",
            f"{masa_eki} için ödeme iadesi kaydedildi.",
            "IADE",
            _uuid(payload.get("payment_id")),
        )

    if olay_turu == "table.closed":
        return (
            set(),
            "Masa hesabı kapatıldı",
            f"{masa_eki} operasyonu kapatıldı.",
            "MASA_OTURUMU",
            _uuid(payload.get("table_session_id")),
        )

    if olay_turu == "table.open_request.created":
        return (
            {"GARSON", "KASA", "MUDUR"},
            "Masa açma isteği",
            f"{masa_eki} açılmak için onay bekliyor.",
            "MASA_ACILMA_ISTEGI",
            _uuid(payload.get("request_id")),
        )

    if olay_turu == "staff.registration.created":
        return (
            set(),
            "Yeni personel başvurusu",
            "Yeni bir kullanıcı hesabı onayınızı bekliyor.",
            "KULLANICI",
            _uuid(payload.get("user_id")),
        )

    return None


def _alicilari_sec(
    kullanicilar: list[tuple[Any, set[str]]],
    hedef_roller: set[str],
) -> list[tuple[Any, str]]:
    """Bildirimi alıcı kullanıcı ve alıcı rolü için ayrı satırlara böler.

    Hesabın tek etkin rolü yöneticiyse hiç bildirim yazılmaz. Yöneticiyle
    birlikte başka rolü olan hesap, yalnızca hedefteki diğer rolleri alır.
    """
    hedef = hedef_roller - {"YONETICI"}
    if not hedef:
        return []
    secilen: list[tuple[Any, str]] = []
    for kullanici, roller in kullanicilar:
        aktif_roller = {rol for rol in roller if rol}
        if aktif_roller == {"YONETICI"}:
            continue
        for kod in sorted(aktif_roller & hedef):
            secilen.append((kullanici, kod))
    return secilen


def _uuid(value: Any) -> UUID | None:
    if isinstance(value, UUID):
        return value
    if not isinstance(value, str):
        return None
    try:
        return UUID(value)
    except ValueError:
        return None


async def olaylardan_bildirim_uret(
    session: AsyncSession,
    olaylar: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Persist actionable notifications in the same transaction as their events."""
    websocket_olaylari: list[dict[str, Any]] = []
    for olay in olaylar:
        payload = dict(olay.get("payload") or {})
        if olay.get("event") == "order.created":
            siparis_id = _uuid(payload.get("order_id"))
            if siparis_id is not None:
                istasyonlar = await session.scalars(
                    select(PreparationStation.kod)
                    .join(
                        OrderItem,
                        OrderItem.hazirlama_istasyonu_id == PreparationStation.id,
                    )
                    .where(
                        OrderItem.siparis_id == siparis_id,
                        OrderItem.durum != "IPTAL",
                    )
                    .distinct()
                )
                payload["_istasyon_kodlari"] = list(istasyonlar)
        if payload.get("masa_numarasi") is None:
            masa_oturumu_id = _uuid(payload.get("table_session_id"))
            if masa_oturumu_id is not None:
                masa_numarasi = await session.scalar(
                    select(Masa.numara)
                    .join(MasaOturumu, MasaOturumu.masa_id == Masa.id)
                    .where(MasaOturumu.id == masa_oturumu_id)
                )
                if masa_numarasi is not None:
                    payload["masa_numarasi"] = masa_numarasi
            else:
                masa_id = _uuid(payload.get("table_id"))
                if masa_id is not None:
                    masa_numarasi = await session.scalar(
                        select(Masa.numara).where(Masa.id == masa_id)
                    )
                    if masa_numarasi is not None:
                        payload["masa_numarasi"] = masa_numarasi
        islenmis_olay = {**olay, "payload": payload}
        tanim = _bildirim_tanimi(islenmis_olay)
        if tanim is None:
            continue
        hedef_roller, baslik, mesaj, varlik_turu, varlik_id = tanim
        if not hedef_roller:
            continue
        hedef = hedef_roller - {"YONETICI"}
        if not hedef:
            continue
        bulunan = await session.scalars(
            select(Kullanici)
            .join(Kullanici.roller)
            .where(
                Kullanici.aktif_mi.is_(True),
                Kullanici.onay_bekliyor.is_(False),
                Kullanici.silinme_tarihi.is_(None),
                Rol.aktif_mi.is_(True),
                Rol.kod.in_(hedef),
            )
            .distinct()
        )
        adaylar = [
            (
                kullanici,
                {rol.kod for rol in kullanici.roller if rol.aktif_mi},
            )
            for kullanici in bulunan.unique()
        ]
        actor_id = _uuid(olay.get("actor_user_id"))
        icerik = {
            anahtar: deger
            for anahtar, deger in payload.items()
            if not str(anahtar).startswith("_")
        }
        for alici, alici_rol_kodu in _alicilari_sec(adaylar, hedef):
            bildirim = Bildirim(
                alici_kullanici_id=alici.id,
                alici_rol_kodu=alici_rol_kodu,
                uretici_kullanici_id=actor_id,
                uretici_turu=olay.get("actor_type", "SISTEM"),
                olay_id=olay["event_id"],
                olay_turu=olay["event"],
                baslik=baslik,
                mesaj=mesaj,
                kaynak_varlik_turu=varlik_turu,
                kaynak_varlik_id=varlik_id,
                icerik=icerik,
            )
            session.add(bildirim)
            await session.flush()
            websocket_olaylari.append({
                "event": "notification.created",
                "user_ids": {str(alici.id)},
                "roles": {alici_rol_kodu},
                "payload": {
                    "notification_id": str(bildirim.id),
                    "alici_rol_kodu": alici_rol_kodu,
                },
            })
    return websocket_olaylari
