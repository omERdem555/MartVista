from typing import TYPE_CHECKING, Optional
from uuid import UUID

from sqlalchemy import Enum as SQLEnum
from sqlalchemy import ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import (
    Base,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)
from app.models.enums import CartStatus

if TYPE_CHECKING:
    from app.models.product import Product
    from app.models.table import Table


class Cart(
    UUIDPrimaryKeyMixin,
    TimestampMixin,
    Base,
):
    __tablename__ = "carts"

    table_id: Mapped[UUID] = mapped_column(
        ForeignKey("tables.id"),
        nullable=False,
    )

    status: Mapped[CartStatus] = mapped_column(
        SQLEnum(CartStatus, name="cart_status"),
        nullable=False,
        default=CartStatus.ACTIVE,
    )

    table: Mapped["Table"] = relationship(
        "Table",
        lazy="selectin",
    )

    items: Mapped[list["CartItem"]] = relationship(
        "CartItem",
        back_populates="cart",
        cascade="all, delete-orphan",
        lazy="selectin",
    )


class CartItem(
    UUIDPrimaryKeyMixin,
    TimestampMixin,
    Base,
):
    __tablename__ = "cart_items"

    cart_id: Mapped[UUID] = mapped_column(
        ForeignKey("carts.id"),
        nullable=False,
    )

    product_id: Mapped[UUID] = mapped_column(
        ForeignKey("products.id"),
        nullable=False,
    )

    quantity: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    customer_note: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    cart: Mapped["Cart"] = relationship(
        "Cart",
        back_populates="items",
    )

    product: Mapped["Product"] = relationship(
        "Product",
        lazy="selectin",
    )