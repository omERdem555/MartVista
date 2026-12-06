from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.core.realtime import RealtimeHub


class FakeWebSocket:
    application_state = SimpleNamespace(name="CONNECTED")

    def __init__(self) -> None:
        self.messages: list[dict] = []

    async def send_json(self, message: dict) -> None:
        self.messages.append(message)


@pytest.mark.asyncio
async def test_station_order_status_is_routed_to_matching_customer_session() -> None:
    hub = RealtimeHub()
    table_session_id = uuid4()
    other_table_session_id = uuid4()
    kitchen = FakeWebSocket()
    waiter = FakeWebSocket()
    customer = FakeWebSocket()
    other_customer = FakeWebSocket()

    await hub.connect(kitchen, {"MUTFAK"})
    await hub.connect(waiter, {"GARSON"})
    await hub.connect(customer, set(), table_session_id)
    await hub.connect(other_customer, set(), other_table_session_id)

    await hub.publish(
        "order.item.status_changed",
        roles={"GARSON", "MUDUR", "BAR", "MUTFAK", "KASA"},
        table_session_id=table_session_id,
        payload={
            "order_id": str(uuid4()),
            "order_item_id": str(uuid4()),
            "table_session_id": str(table_session_id),
            "status": "HAZIRLANIYOR",
            "order_status": "HAZIRLANIYOR",
        },
    )

    assert len(kitchen.messages) == 1
    assert len(waiter.messages) == 1
    assert len(customer.messages) == 1
    assert other_customer.messages == []
    assert customer.messages[0]["payload"]["status"] == "HAZIRLANIYOR"


@pytest.mark.asyncio
async def test_notification_event_is_scoped_by_user_and_active_role() -> None:
    hub = RealtimeHub()
    user_id = str(uuid4())
    admin_tab = FakeWebSocket()
    waiter_tab = FakeWebSocket()
    cashier_tab = FakeWebSocket()
    other_user_waiter = FakeWebSocket()

    await hub.connect(admin_tab, {"YONETICI"}, user_id=user_id)
    await hub.connect(waiter_tab, {"GARSON"}, user_id=user_id)
    await hub.connect(cashier_tab, {"KASA"}, user_id=user_id)
    await hub.connect(other_user_waiter, {"GARSON"}, user_id=str(uuid4()))

    await hub.publish(
        "notification.created",
        user_ids={user_id},
        roles={"GARSON"},
        payload={"notification_id": str(uuid4()), "alici_rol_kodu": "GARSON"},
    )

    assert admin_tab.messages == []
    assert cashier_tab.messages == []
    assert other_user_waiter.messages == []
    assert len(waiter_tab.messages) == 1
    assert waiter_tab.messages[0]["payload"]["alici_rol_kodu"] == "GARSON"
