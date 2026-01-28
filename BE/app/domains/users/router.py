# app/domains/users/router.py
from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db.session import get_db
from app.api.dependencies import get_current_user_id
from app.domains.users import service
from app.domains.users.schema import DeviceLinkRequest, DeviceLinkResponse

router = APIRouter(prefix="/app/users", tags=["users"])


@router.delete("/me", status_code=status.HTTP_200_OK)
async def delete_me(
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """
    access 토큰만으로 회원 탈퇴
    """
    try:
        await service.delete_user(db, user_id=user_id)
    except service.UserNotFound:
        # 이미 삭제된 경우도 멱등하게 처리
        pass

    return {"ok": True}


@router.post(
    "/device", response_model=DeviceLinkResponse, status_code=status.HTTP_200_OK
)
async def link_device(
    payload: DeviceLinkRequest,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """
    기기 연동
    POST /api/v1/app/users/device
    body: { "serial_no": "..." }
    """
    try:
        device_id, serial_no = await service.link_device(
            db,
            user_id=user_id,
            serial_no=payload.serial_no,
        )
    except service.InvalidSerial:
        raise HTTPException(status_code=400, detail="INVALID_SERIAL")
    except service.DeviceNotFound:
        raise HTTPException(status_code=404, detail="DEVICE_NOT_FOUND")

    return DeviceLinkResponse(device_id=device_id, serial_no=serial_no)
