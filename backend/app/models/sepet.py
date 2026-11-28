from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Optional
from uuid import UUID

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship, synonym

from app.models.base import (
    Base,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)
from app.models.enumlar import SepetDurumu

if TYPE_CHECKING:
    from app.models.urun import Product
    from app.models.masa_oturumu import MasaOturumu
    from app.models.musteri_oturumu import MusteriOturumu


class Sepet(
    UUIDPrimaryKeyMixin,
    TimestampMixin,
    Base,
):
    __tablename__ = "sepetler"

    musteri_oturum_id: Mapped[UUID] = mapped_column(
        ForeignKey("musteri_oturumlari.id"),
        nullable=False,
        unique=True,
    )

    durum: Mapped[SepetDurumu] = mapped_column(
        String(20),
        nullable=False,
        default=SepetDurumu.AKTIF,
    )

    musteri_oturumu: Mapped["MusteriOturumu"] = relationship(
        "MusteriOturumu",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    kalemler: Mapped[list["SepetKalemi"]] = relationship(
        "SepetKalemi",
        back_populates="sepet",
        cascade="all, delete-orphan",
        lazy="selectin",
    )


class SepetKalemi(
    UUIDPrimaryKeyMixin,
    TimestampMixin,
    Base,
):
    __tablename__ = "sepet_kalemleri"

    sepet_id: Mapped[UUID] = mapped_column(
        ForeignKey("sepetler.id", ondelete="CASCADE"),
        nullable=False,
    )

    urun_id: Mapped[UUID] = mapped_column(
        ForeignKey("urunler.id"),
        nullable=False,
    )

    adet: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    musteri_notu: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    sepet: Mapped["Sepet"] = relationship(
        "Sepet",
        back_populates="kalemler",
    )

    urun: Mapped["Product"] = relationship(
        "Product",
        lazy="selectin",
    )

    def __init__(
        self,
        cart_id: UUID | None = None,
        product_id: UUID | None = None,
        quantity: int | None = None,
        customer_note: str | None = None,
        **kwargs,
    ) -> None:
        if cart_id is not None:
            kwargs["sepet_id"] = cart_id
        if product_id is not None:
            kwargs["urun_id"] = product_id
        if quantity is not None:
            kwargs["adet"] = quantity
        if customer_note is not None:
            kwargs["musteri_notu"] = customer_note
        super().__init__(**kwargs)

    cart_id = synonym("sepet_id")
    product_id = synonym("urun_id")
    quantity = synonym("adet")
    customer_note = synonym("musteri_notu")

    def __init__(self, table_id: UUID | None = None, status=None, **kwargs) -> None:
        super().__init__(**kwargs)
        if status is not None:
            if hasattr(status, "value"):
                status = status.value
            self.durum = status
        if table_id is not None:
            masa_oturumu = __import__(
                "app.models.masa_oturumu",
                fromlist=["MasaOturumu"],
            ).MasaOturumu(
                masa_id=table_id,
                durum="ACIK",
            )
            musteri_oturumu = __import__(
                "app.models.musteri_oturumu",
                fromlist=["MusteriOturumu"],
            ).MusteriOturumu(
                masa_oturumu=masa_oturumu,
                oturum_anahtari_hash=__import__("uuid").uuid4().hex,
                durum="AKTIF",
                son_kullanma_tarihi=datetime.now() + timedelta(hours=12),
            )
            self.musteri_oturumu = musteri_oturumu

    table_id = property(
        lambda self: (
            self.musteri_oturumu.masa_oturumu.masa_id
            if self.musteri_oturumu is not None
            else None
        )
    )
    status = synonym("durum")
    items = synonym("kalemler")


Cart = Sepet
CartItem = SepetKalemi