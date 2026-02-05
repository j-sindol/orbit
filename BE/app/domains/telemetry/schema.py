from datetime import datetime
from typing import Any

from pydantic import BaseModel


class MQTTBasePayload(BaseModel):
    device_id: str | None = None
    timestamp: datetime | None = None


class HeartbeatPayload(MQTTBasePayload):
    battery_level: int | None = None
    is_driving: bool | None = None
    is_charging: bool | None = None
    wifi_rssi: int | None = None
    system_status: str | None = None


class EventPayload(MQTTBasePayload):
    event_type: str | None = None
    event_data: dict[str, Any] | None = None
    context_id: str | None = None
    data: dict[str, Any] | None = None
