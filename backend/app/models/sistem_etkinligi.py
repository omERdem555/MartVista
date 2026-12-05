from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, UUIDPrimaryKeyMixin


class SistemEtkinligi(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "sistem_etkinlikleri"

    kullanici_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("kullanicilar.id", ondelete="SET NULL"),
        nullable=True,
    )
    kullanici_adi: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    ad_soyad: Mapped[Optional[str]] = mapped_column(
        String(150),
        nullable=True,
    )
    rol_kodu: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )
    istasyon: Mapped[str] = mapped_column(String(40), nullable=False)
    yontem: Mapped[str] = mapped_column(String(10), nullable=False)
    yol: Mapped[str] = mapped_column(String(500), nullable=False)
    sonuc_kodu: Mapped[int] = mapped_column(Integer, nullable=False)
    sonuc: Mapped[str] = mapped_column(String(20), nullable=False)
    olusturma_tarihi: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    __table_args__ = (
        CheckConstraint(
            "sonuc IN ('BASARILI', 'BASARISIZ')",
            name="ck_sistem_etkinlikleri_sonuc",
        ),
        Index("idx_sistem_etkinlikleri_tarih", "olusturma_tarihi"),
        Index(
            "idx_sistem_etkinlikleri_kullanici_tarih",
            "kullanici_id",
            "olusturma_tarihi",
        ),
        Index(
            "idx_sistem_etkinlikleri_istasyon_tarih",
            "istasyon",
            "olusturma_tarihi",
        ),
    )
