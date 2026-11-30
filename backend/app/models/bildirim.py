from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, UUIDPrimaryKeyMixin


class Bildirim(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "bildirimler"

    alici_kullanici_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("kullanicilar.id"),
        nullable=True,
    )
    olay_turu: Mapped[str] = mapped_column(String(100), nullable=False)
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
    olusturma_tarihi: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    __table_args__ = (
        Index(
            "idx_bildirimler_alici_okundu",
            "alici_kullanici_id",
            "okundu_mu",
        ),
        Index("idx_bildirimler_tarih", "olusturma_tarihi"),
    )
