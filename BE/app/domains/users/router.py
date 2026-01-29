# app/domains/users/router.py
from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db.session import get_db
from app.api.dependencies import get_current_user, get_current_user_id
from app.domains.users import service
from app.domains.users.schema import DeviceLinkRequest, DeviceLinkResponse, UserMeResponse

router = APIRouter(prefix="/app/users", tags=["users"])


@router.get("/me", response_model=UserMeResponse)
async def get_me(user=Depends(get_current_user)):
    """
    현재 유저 정보 조회
    """
    return UserMeResponse(
        id=user.id,
        email=user.email,
        nickname=user.nickname,
        name=user.name,
        birth=user.birth,
        device_id=user.device_id,
    )


@router.delete("/me", status_code=status.HTTP_200_OK)
async def delete_me(
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """
    access 토큰으로 회원 탈퇴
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
    Serial no으로 기기 연동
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
