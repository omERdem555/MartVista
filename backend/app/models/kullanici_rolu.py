from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class KullaniciRolu(Base):
    __tablename__ = "kullanici_rolleri"

    kullanici_id: Mapped[UUID] = mapped_column(
        ForeignKey("kullanicilar.id"),
        primary_key=True,
    )
    rol_id: Mapped[UUID] = mapped_column(
        ForeignKey("roller.id"),
        primary_key=True,
    )
