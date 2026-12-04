from decimal import Decimal
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.sepet import SepetKalemi
    from app.models.urun_secenegi import UrunSecenegi


class SepetKalemSecenegi(
    UUIDPrimaryKeyMixin,
    TimestampMixin,
    Base,
):
    __tablename__ = "sepet_kalem_secenekleri"

    sepet_kalemi_id: Mapped[UUID] = mapped_column(
        ForeignKey("sepet_kalemleri.id", ondelete="CASCADE"),
        nullable=False,
    )
    urun_secenegi_id: Mapped[UUID] = mapped_column(
        ForeignKey("urun_secenekleri.id"),
        nullable=False,
    )
    secenek_adi: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )
    ek_fiyat: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )

    sepet_kalemi: Mapped["SepetKalemi"] = relationship(
        "SepetKalemi",
        back_populates="secenekler",
    )
    urun_secenegi: Mapped["UrunSecenegi"] = relationship(
        "UrunSecenegi",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint(
            "ek_fiyat >= 0",
            name="ck_sepet_kalem_secenekleri_ek_fiyat",
        ),
        UniqueConstraint(
            "sepet_kalemi_id",
            "urun_secenegi_id",
            name="uq_sepet_kalemi_urun_secenegi",
        ),
    )
