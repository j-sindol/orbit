from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


# 1. payload (실제 센서 데이터)
class SensorPayload(BaseModel):
    temp: float
    humid: float
    # 추후 센서가 추가되면 여기에 필드 추가 (ex: co2: float)


# 2. MQTT 전체 메시지 구조
class MQTTMessageSchema(BaseModel):
    serial_no: str = Field(..., description="기기 고유 시리얼 넘버")
    # payload: SensorPayload = Field(..., description="센서 데이터 객체")
    payload: Dict[str, Any] = Field(..., description="센서 데이터 객체(임시)")

    battery: Optional[int] = None
    is_driving: Optional[bool] = False
    ts: Optional[datetime] = None

    class Config:
        from_attributes = True
