# app/domains/users/router.py
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db.session import get_db
from app.api.dependencies import get_current_user_id
from app.domains.users import service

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
