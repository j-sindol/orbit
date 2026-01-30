from app.core.db.base import Base
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    SmallInteger,
    String,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func


class DeviceStatusLog(Base):
    __tablename__ = "device_status_logs"
    __table_args__ = {"schema": "orbit"}

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(
        Integer,
        ForeignKey("orbit.devices.id", ondelete="CASCADE"),
        nullable=False,
    )
    battery_percent = Column(SmallInteger, nullable=True)
    is_online = Column(Boolean, nullable=True)
    is_driving = Column(Boolean, nullable=True)
    payload = Column(JSONB, nullable=False)
    status_type = Column(
        String, nullable=False
    )  # 예: 'SENSOR_STATUS', 'HEARTBEAT'
    ts = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
