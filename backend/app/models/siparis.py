from decimal import Decimal
from typing import TYPE_CHECKING, Optional
from uuid import UUID

from sqlalchemy import ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship, synonym

from app.models.base import (
    Base,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)
from app.models.enumlar import (
    SiparisDurumu,
    SiparisKalemDurumu,
    SiparisKaynagi,
)

if TYPE_CHECKING:
    from app.models.urun import Product
    from app.models.masa_oturumu import MasaOturumu


class Siparis(
    UUIDPrimaryKeyMixin,
    TimestampMixin,
    Base,
):
    __tablename__ = "siparisler"

    masa_oturum_id: Mapped[UUID] = mapped_column(
        ForeignKey("masa_oturumlari.id"),
        nullable=False,
    )

    kaynak: Mapped[SiparisKaynagi] = mapped_column(
        String(20),
        nullable=False,
    )

    durum: Mapped[SiparisDurumu] = mapped_column(
        String(20),
        nullable=False,
        default=SiparisDurumu.YENI,
    )

    masa_oturumu: Mapped["MasaOturumu"] = relationship(
        "MasaOturumu",
        lazy="selectin",
    )

    kalemler: Mapped[list["SiparisKalemi"]] = relationship(
        "SiparisKalemi",
        back_populates="siparis",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def __init__(
        self,
        table_id: Optional[UUID] = None,
        source=None,
        status=None,
        **kwargs,
    ) -> None:
        if source is not None:
            kwargs["kaynak"] = getattr(source, "value", source)
        if status is not None:
            kwargs["durum"] = getattr(status, "value", status)
        super().__init__(**kwargs)
        if table_id is not None:
            masa_oturumu = __import__(
                "app.models.masa_oturumu",
                fromlist=["MasaOturumu"],
            ).MasaOturumu(
                masa_id=table_id,
                durum="ACIK",
            )
            self.masa_oturumu = masa_oturumu

    table_id = property(
        lambda self: (
            self.masa_oturumu.masa_id
            if self.masa_oturumu is not None
            else None
        )
    )
    source = synonym("kaynak")
    status = synonym("durum")
    items = synonym("kalemler")


class SiparisKalemi(
    UUIDPrimaryKeyMixin,
    TimestampMixin,
    Base,
):
    __tablename__ = "siparis_kalemleri"

    siparis_id: Mapped[UUID] = mapped_column(
        ForeignKey("siparisler.id", ondelete="CASCADE"),
        nullable=False,
    )

    urun_id: Mapped[UUID] = mapped_column(
        ForeignKey("urunler.id"),
        nullable=False,
    )

    urun_adi: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    birim_fiyat: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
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

    durum: Mapped[SiparisKalemDurumu] = mapped_column(
        String(20),
        nullable=False,
        default=SiparisKalemDurumu.YENI,
    )

    hazirlama_istasyonu_id: Mapped[UUID] = mapped_column(
        ForeignKey("hazirlama_istasyonlari.id"),
        nullable=False,
    )

    siparis: Mapped["Siparis"] = relationship(
        "Siparis",
        back_populates="kalemler",
    )

    urun: Mapped["Product"] = relationship(
        "Product",
        lazy="selectin",
    )

    def __init__(
        self,
        order_id: Optional[UUID] = None,
        product_id: Optional[UUID] = None,
        product_name: Optional[str] = None,
        unit_price=None,
        quantity: Optional[int] = None,
        customer_note: Optional[str] = None,
        status=None,
        preparation_station_id: Optional[UUID] = None,
        **kwargs,
    ) -> None:
        if order_id is not None:
            kwargs["siparis_id"] = order_id
        if product_id is not None:
            kwargs["urun_id"] = product_id
        if product_name is not None:
            kwargs["urun_adi"] = product_name
        if unit_price is not None:
            kwargs["birim_fiyat"] = unit_price
        if quantity is not None:
            kwargs["adet"] = quantity
        if customer_note is not None:
            kwargs["musteri_notu"] = customer_note
        if status is not None:
            kwargs["durum"] = getattr(status, "value", status)
        if preparation_station_id is not None:
            kwargs["hazirlama_istasyonu_id"] = preparation_station_id
        super().__init__(**kwargs)

    order_id = synonym("siparis_id")
    product_id = synonym("urun_id")
    product_name = synonym("urun_adi")
    unit_price = synonym("birim_fiyat")
    quantity = synonym("adet")
    customer_note = synonym("musteri_notu")
    status = synonym("durum")
    preparation_station_id = synonym("hazirlama_istasyonu_id")


Order = Siparis
OrderItem = SiparisKalemi