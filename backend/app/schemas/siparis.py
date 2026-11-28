from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.enumlar import OrderSource, OrderStatus



class OrderResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: UUID
    masa_oturum_id: UUID
    kaynak: OrderSource
    durum: OrderStatus

    @property
    def table_id(self) -> UUID:
        return self.masa_oturum_id

    @property
    def source(self) -> OrderSource:
        return self.kaynak

    @property
    def status(self) -> OrderStatus:
        return self.durum