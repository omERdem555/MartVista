from datetime import datetime
from typing import Optional
from typing import Any
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Index, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, UUIDPrimaryKeyMixin


class DenetimKaydi(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "denetim_kayitlari"

    islem_yapan_kullanici_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("kullanicilar.id"),
        nullable=True,
    )
    varlik_turu: Mapped[str] = mapped_column(String(100), nullable=False)
    varlik_id: Mapped[UUID] = mapped_column(nullable=False)
    islem: Mapped[str] = mapped_column(String(100), nullable=False)
    eski_deger: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    yeni_deger: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    olusturma_tarihi: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    __table_args__ = (
        Index("idx_denetim_varlik", "varlik_turu", "varlik_id"),
        Index("idx_denetim_islem_yapan", "islem_yapan_kullanici_id"),
        Index("idx_denetim_tarih", "olusturma_tarihi"),
    )
