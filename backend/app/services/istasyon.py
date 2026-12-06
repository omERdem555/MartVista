from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import AppException
from app.models import (
    Masa,
    MasaOturumu,
    Order,
    OrderItem,
    PreparationStation,
)


class IstasyonService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def siparisleri_listele(self, istasyon_kodu: str) -> list[dict[str, object]]:
        if istasyon_kodu not in {"BAR", "MUTFAK"}:
            raise AppException("Geçersiz hazırlama istasyonu.", 422)

        sonuc = await self.session.execute(
            select(OrderItem, Order, Masa)
            .join(Order, OrderItem.siparis_id == Order.id)
            .join(MasaOturumu, Order.masa_oturum_id == MasaOturumu.id)
            .join(Masa, MasaOturumu.masa_id == Masa.id)
            .join(
                PreparationStation,
                OrderItem.hazirlama_istasyonu_id == PreparationStation.id,
            )
            .options(
                selectinload(OrderItem.secenekler),
                selectinload(OrderItem.degisiklik_istekleri),
            )
            .where(
                PreparationStation.kod == istasyon_kodu,
                MasaOturumu.durum == "ACIK",
                Order.durum.not_in(("IPTAL", "TESLIM_EDILDI")),
                OrderItem.durum != "IPTAL",
            )
            .order_by(Order.olusturma_tarihi, OrderItem.olusturma_tarihi)
        )

        siparisler: dict[UUID, dict[str, object]] = {}
        for kalem, siparis, masa in sonuc:
            siparis_cevabi = siparisler.setdefault(
                siparis.id,
                {
                    "id": siparis.id,
                    "masa_numarasi": masa.numara,
                    "kaynak": siparis.kaynak,
                    "durum": siparis.durum,
                    "olusturma_tarihi": siparis.olusturma_tarihi,
                    "kalemler": [],
                },
            )
            siparis_cevabi["kalemler"].append({
                "id": kalem.id,
                "urun_adi": kalem.urun_adi,
                "adet": kalem.adet,
                "durum": kalem.durum,
                "musteri_notu": kalem.musteri_notu,
                "secenekler": [secenek.secenek_adi for secenek in kalem.secenekler],
                "degisiklikler": [
                    istek.aciklama
                    for istek in kalem.degisiklik_istekleri
                    if istek.durum == "KABUL_EDILDI"
                ],
            })

        return list(siparisler.values())
