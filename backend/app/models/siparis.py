from decimal import Decimal
from typing import TYPE_CHECKING, Optional
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enumlar import (
    SiparisDurumu,
    SiparisKalemDurumu,
    SiparisKaynagi,
)

if TYPE_CHECKING:
    from app.models.masa_oturumu import MasaOturumu
    from app.models.siparis_kalem_secenegi import SiparisKalemSecenegi
    from app.models.siparis_degisiklik_istegi import SiparisDegisiklikIstegi
    from app.models.urun import Product


class Siparis(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "siparisler"

    masa_oturum_id: Mapped[UUID] = mapped_column(
        ForeignKey("masa_oturumlari.id"),
        nullable=False,
    )
    musteri_oturum_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("musteri_oturumlari.id"),
        nullable=True,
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

    __table_args__ = (
        CheckConstraint(
            "kaynak IN ('QR', 'GARSON')",
        ),
        CheckConstraint(
            "durum IN ('YENI', 'HAZIRLANIYOR', 'HAZIR', 'TESLIM_EDILDI', 'IPTAL')",
        ),
        Index("idx_siparisler_masa_oturumu", "masa_oturum_id"),
        Index("idx_siparisler_musteri_oturumu", "musteri_oturum_id"),
        Index("idx_siparisler_durum", "durum"),
        Index("idx_siparisler_tarih", "olusturma_tarihi"),
        Index("idx_siparisler_kaynak", "kaynak"),
    )


class SiparisKalemi(UUIDPrimaryKeyMixin, TimestampMixin, Base):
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
    hazirlama_istasyonu_id: Mapped[UUID] = mapped_column(
        ForeignKey("hazirlama_istasyonlari.id"),
        nullable=False,
    )
    durum: Mapped[SiparisKalemDurumu] = mapped_column(
        String(20),
        nullable=False,
        default=SiparisKalemDurumu.YENI,
    )

    siparis: Mapped["Siparis"] = relationship(
        "Siparis",
        back_populates="kalemler",
    )
    urun: Mapped["Product"] = relationship(
        "Product",
        lazy="selectin",
    )
    secenekler: Mapped[list["SiparisKalemSecenegi"]] = relationship(
        "SiparisKalemSecenegi",
        back_populates="siparis_kalemi",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    degisiklik_istekleri: Mapped[list["SiparisDegisiklikIstegi"]] = relationship(
        "SiparisDegisiklikIstegi",
        back_populates="siparis_kalemi",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint(
            "birim_fiyat >= 0",
        ),
        CheckConstraint("adet > 0 AND adet <= 99"),
        CheckConstraint(
            "durum IN ('YENI', 'HAZIRLANIYOR', 'HAZIR', 'TESLIM_EDILDI', 'IPTAL')",
        ),
        Index("idx_siparis_kalemleri_siparis", "siparis_id"),
        Index("idx_siparis_kalemleri_durum", "durum"),
        Index(
            "idx_siparis_kalemleri_istasyon_durum",
            "hazirlama_istasyonu_id",
            "durum",
        ),
        Index("idx_siparis_kalemleri_tarih", "olusturma_tarihi"),
    )


Order = Siparis
OrderItem = SiparisKalemi
