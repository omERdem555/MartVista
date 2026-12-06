from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UUIDPrimaryKeyMixin


class SiparisDegisiklikIstegi(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "siparis_degisiklik_istekleri"

    siparis_id: Mapped[UUID] = mapped_column(
        ForeignKey("siparisler.id", ondelete="CASCADE"),
        nullable=False,
    )
    siparis_kalemi_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("siparis_kalemleri.id", ondelete="SET NULL"),
        nullable=True,
    )
    musteri_oturum_id: Mapped[UUID] = mapped_column(
        ForeignKey("musteri_oturumlari.id"),
        nullable=False,
    )
    aciklama: Mapped[str] = mapped_column(Text, nullable=False)
    durum: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        server_default="BEKLIYOR",
    )
    olusturma_tarihi: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    karara_baglanma_tarihi: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    karara_baglayan_kullanici_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("kullanicilar.id"),
        nullable=True,
    )
    siparis_kalemi: Mapped[Optional["SiparisKalemi"]] = relationship(
        "SiparisKalemi",
        back_populates="degisiklik_istekleri",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint(
            "durum IN ('BEKLIYOR', 'KABUL_EDILDI', 'REDDEDILDI')",
            name="ck_siparis_degisiklik_istekleri_durum",
        ),
        Index(
            "idx_siparis_degisiklik_istekleri_durum",
            "durum",
        ),
        Index(
            "idx_siparis_degisiklik_istekleri_siparis",
            "siparis_id",
        ),
        Index(
            "idx_siparis_degisiklik_istekleri_kalem",
            "siparis_kalemi_id",
        ),
    )
