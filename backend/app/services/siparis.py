from uuid import UUID

from app.core.exceptions import AppException
from app.models import Cart, Order, OrderItem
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

        if cart.durum != CartStatus.AKTIF:
            raise AppException("Sepet aktif değil.")

        if not cart.kalemler:
            raise AppException("Sepet boş.")

        order = Order(
            masa_oturum_id=cart.musteri_oturumu.masa_oturum_id,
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

            if not product.aktif_mi:
                raise AppException(
                    f"Ürün aktif değil: {product.id}",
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
            )

            await self.order_repository.add(order_item)

        cart.durum = CartStatus.GONDERILDI

        await self.cart_repository.add(cart)

        return order

    async def create_order_from_cart(self, cart_id: UUID) -> Order:
        return await self.sepetten_siparis_olustur(cart_id)


OrderService = SiparisService