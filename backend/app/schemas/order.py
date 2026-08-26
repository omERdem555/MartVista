from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.enums import OrderSource, OrderStatus


class OrderResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: UUID
    table_id: UUID
    source: OrderSource
    status: OrderStatus