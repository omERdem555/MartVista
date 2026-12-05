from typing import TYPE_CHECKING, Optional
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enumlar import SepetDurumu

if TYPE_CHECKING:
    from app.models.musteri_oturumu import MusteriOturumu
    from app.models.sepet_kalem_secenegi import SepetKalemSecenegi
    from app.models.urun import Product


class Sepet(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "sepetler"

    musteri_oturum_id: Mapped[UUID] = mapped_column(
        ForeignKey("musteri_oturumlari.id"),
        nullable=False,
    )
    durum: Mapped[SepetDurumu] = mapped_column(
        String(20),
        nullable=False,
        default=SepetDurumu.AKTIF,
    )

    musteri_oturumu: Mapped["MusteriOturumu"] = relationship(
        "MusteriOturumu",
        lazy="selectin",
    )
    kalemler: Mapped[list["SepetKalemi"]] = relationship(
        "SepetKalemi",
        back_populates="sepet",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint("durum IN ('AKTIF', 'GONDERILDI', 'TERKEDILDI')"),
        Index(
            "uq_aktif_sepet_musteri_oturumu",
            "musteri_oturum_id",
            unique=True,
            postgresql_where=(durum == "AKTIF"),
        ),
    )


class SepetKalemi(UUIDPrimaryKeyMixin, TimestampMixin, Base):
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
    secenekler: Mapped[list["SepetKalemSecenegi"]] = relationship(
        "SepetKalemSecenegi",
        back_populates="sepet_kalemi",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint("adet > 0"),
        Index("idx_sepet_kalemleri_sepet", "sepet_id"),
    )


Cart = Sepet
CartItem = SepetKalemi
