# app/domains/users/service.py
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.users.model import User
from app.domains.devices.model import Device


class InvalidSerial(Exception):
    pass


class DeviceNotFound(Exception):
    pass


class UserNotFound(Exception):
    pass


async def delete_user(db: AsyncSession, *, user_id: int) -> None:
    async with db.begin():
        result = await db.execute(delete(User).where(User.id == user_id))
        if result.rowcount == 0:
            raise UserNotFound()


async def link_device(
    db: AsyncSession,
    *,
    user_id: int,
    serial_no: str,
) -> tuple[int, str]:
    """
    로그인 유저(user_id)가 기기(serial_no)를 연동한다.
    - devices.serial_no가 없으면 DeviceNotFound
    - 중복 연동 허용 (다른 유저가 이미 같은 device를 연동해도 허용)
    """
    sn = (serial_no or "").strip()
    if not sn:
        raise InvalidSerial()

    # 1) device 조회
    result = await db.execute(select(Device).where(Device.serial_no == sn))
    device = result.scalar_one_or_none()
    if device is None:
        raise DeviceNotFound()

    # 2) user 조회
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise UserNotFound()

    # 3) 연동
    user.device_id = device.id

    # await db.commit()
    return device.id, device.serial_no
