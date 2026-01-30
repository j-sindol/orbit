import logging

from app.domains.devices.model import Device
from app.domains.telemetry.model import DeviceStatusLog
from app.domains.telemetry.schema import MQTTMessageSchema
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.sql import func

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


async def save_sensor_data(db: AsyncSession, message: MQTTMessageSchema):
    # 1. 시리얼 넘버로 기기 찾기
    query = select(Device).where(Device.serial_no == message.serial_no)
    result = await db.execute(query)
    device = result.scalar_one_or_none()

    if not device:
        logger.error(
            f"[로그 저장 실패] 등록되지 않은 기기입니다: {message.serial_no}"
        )
        return

    # 2. 저장할 데이터 객체 생성
    new_log = DeviceStatusLog(
        device_id=device.id,
        payload=message.payload,
        battery_percent=message.battery,
        is_driving=message.is_driving,
        status_type="SENSOR_STATUS",
        ts=message.ts if message.ts else func.now(),
    )

    # 3. DB 저장
    try:
        db.add(new_log)
        await db.commit()
        logger.info(
            f"[로그 저장 완료] Device({message.serial_no}) Log Saved. ID: {new_log.id}"
        )
    except Exception as e:
        await db.rollback()
        logger.error(f"[DB 에러 발생] 저장 중 오류 발생: {e}")
