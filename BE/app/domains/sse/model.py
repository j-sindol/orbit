from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base


# 정아님 데이터 저장 로직 연동시 지울것
class AIImgResult(Base):
    __tablename__ = "ai_img_result"
    __table_args__ = {"schema": "orbit"}

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    device_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("orbit.devices.id", ondelete="SET NULL"),
        nullable=True,
    )
    source_event_log_id: Mapped[int | None] = mapped_column(
        BigInteger,
        nullable=True,
    )
    input_payload: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    ai_response: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
