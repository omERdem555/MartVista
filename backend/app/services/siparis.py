from datetime import datetime, timezone
from uuid import UUID

from app.core.exceptions import AppException
from app.db.session import queue_realtime_event
from app.models import Order, OrderItem, SiparisKalemSecenegi
from app.models.enumlar import (
    CartStatus,
    OrderItemStatus,
    OrderSource,
    OrderStatus,
)
from app.repositories.sepet import CartRepository
from app.repositories.siparis import OrderRepository
from app.repositories.urun import ProductRepository


class SiparisService:
    """Sepetten sipariş oluşturmaktan sorumlu servis."""

    def __init__(
        self,
        cart_repository: CartRepository,
        product_repository: ProductRepository,
        order_repository: OrderRepository,
    ) -> None:
        self.cart_repository = cart_repository
        self.product_repository = product_repository
        self.order_repository = order_repository

    async def sepetten_siparis_olustur(
        self,
        sepet_id: UUID,
    ) -> Order:
        cart = await self.cart_repository.get_by_id(sepet_id)

        if cart is None:
            raise AppException("Sepet bulunamadı.")

        cart = await self.cart_repository.sepeti_kilitle(sepet_id)
        if cart is None:
            raise AppException("Sepet bulunamadı.")

        if cart.durum != CartStatus.AKTIF:
            raise AppException("Sepet aktif değil.")

        musteri_oturumu = cart.musteri_oturumu
        masa_oturumu = await self.cart_repository.masa_oturumunu_kilitle(
            musteri_oturumu.masa_oturum_id,
        )
        musteri_oturumu = (
            await self.cart_repository.musteri_oturumunu_kilitle(
                musteri_oturumu.id,
            )
        )
        if (
            masa_oturumu is None
            or musteri_oturumu is None
            or musteri_oturumu.durum != "AKTIF"
            or musteri_oturumu.son_kullanma_tarihi
            <= datetime.now(timezone.utc)
            or masa_oturumu.durum != "ACIK"
            or not masa_oturumu.masa.aktif_mi
        ):
            raise AppException(
                "Masa veya müşteri oturumu artık siparişe açık değil.",
                409,
            )

        if not cart.kalemler:
            raise AppException("Sepet boş.")

        order = Order(
            masa_oturum_id=musteri_oturumu.masa_oturum_id,
            musteri_oturum_id=musteri_oturumu.id,
            kaynak=OrderSource.QR,
            durum=OrderStatus.YENI,
        )

        await self.order_repository.add(order)

        for cart_item in cart.kalemler:
            product = await self.product_repository.get_by_id(
                cart_item.urun_id,
            )

            if product is None:
                raise AppException(
                    f"Ürün bulunamadı: {cart_item.urun_id}",
                )

            if (
                not product.aktif_mi
                or product.silinme_tarihi is not None
                or not product.category.aktif_mi
                or product.category.silinme_tarihi is not None
            ):
                raise AppException(
                    f"Ürün aktif değil: {product.id}",
                )

            siparis_secenekleri = []
            for sepet_secenegi in cart_item.secenekler:
                urun_secenegi = sepet_secenegi.urun_secenegi
                if (
                    not urun_secenegi.aktif_mi
                    or urun_secenegi.silinme_tarihi is not None
                    or urun_secenegi.urun_id != product.id
                ):
                    raise AppException(
                        "Sepetteki ürün seçeneklerinden biri artık kullanılamıyor.",
                        409,
                    )
                siparis_secenekleri.append(
                    SiparisKalemSecenegi(
                        urun_secenegi_id=urun_secenegi.id,
                        secenek_adi=sepet_secenegi.secenek_adi,
                        ek_fiyat=sepet_secenegi.ek_fiyat,
                    )
                )

            order_item = OrderItem(
                siparis_id=order.id,
                urun_id=product.id,
                urun_adi=product.ad,
                birim_fiyat=product.fiyat,
                adet=cart_item.adet,
                musteri_notu=cart_item.musteri_notu,
                durum=OrderItemStatus.YENI,
                hazirlama_istasyonu_id=(
                    product.hazirlama_istasyonu_id
                ),
                secenekler=siparis_secenekleri,
            )

            await self.order_repository.add(order_item)

        cart.durum = CartStatus.GONDERILDI

        await self.cart_repository.add(cart)

        masa_oturum_id = musteri_oturumu.masa_oturum_id
        queue_realtime_event(
            self.order_repository.session,
            "order.created",
            roles={"GARSON", "MUDUR", "BAR", "MUTFAK"},
            table_session_id=masa_oturum_id,
            actor_type="MUSTERI",
            payload={
                "order_id": str(order.id),
                "table_session_id": str(masa_oturum_id),
                "source": "QR",
            },
        )

        return order

    async def create_order_from_cart(self, cart_id: UUID) -> Order:
        return await self.sepetten_siparis_olustur(cart_id)


OrderService = SiparisService
