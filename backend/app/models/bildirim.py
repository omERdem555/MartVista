from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UUIDPrimaryKeyMixin


class Bildirim(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "bildirimler"

    alici_kullanici_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("kullanicilar.id"),
        nullable=True,
    )
    alici_rol_kodu: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )
    uretici_kullanici_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("kullanicilar.id", ondelete="SET NULL"),
        nullable=True,
    )
    uretici_turu: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="SISTEM",
        server_default="SISTEM",
    )
    olay_id: Mapped[UUID] = mapped_column(nullable=False)
    olay_turu: Mapped[str] = mapped_column(String(100), nullable=False)
    baslik: Mapped[str] = mapped_column(String(150), nullable=False)
    mesaj: Mapped[str] = mapped_column(Text, nullable=False)
    kaynak_varlik_turu: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    kaynak_varlik_id: Mapped[Optional[UUID]] = mapped_column(nullable=True)
    icerik: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        server_default="'{}'::jsonb",
    )
    okundu_mu: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default="false",
    )
    okundu_tarihi: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    olusturma_tarihi: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    alici: Mapped[Optional["Kullanici"]] = relationship(
        "Kullanici",
        foreign_keys=[alici_kullanici_id],
    )
    uretici_kullanici: Mapped[Optional["Kullanici"]] = relationship(
        "Kullanici",
        foreign_keys=[uretici_kullanici_id],
    )

    __table_args__ = (
        UniqueConstraint(
            "olay_id",
            "alici_kullanici_id",
            "alici_rol_kodu",
            name="uq_bildirimler_olay_alici_rol",
        ),
        Index(
            "idx_bildirimler_alici_okundu",
            "alici_kullanici_id",
            "okundu_mu",
        ),
        Index(
            "idx_bildirimler_alici_tarih",
            "alici_kullanici_id",
            "olusturma_tarihi",
        ),
        Index(
            "idx_bildirimler_alici_rol_okundu",
            "alici_kullanici_id",
            "alici_rol_kodu",
            "okundu_mu",
        ),
        Index("idx_bildirimler_tarih", "olusturma_tarihi"),
    )
