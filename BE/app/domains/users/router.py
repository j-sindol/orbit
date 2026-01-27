from fastapi import APIRouter, Depends, HTTPException, status, Header
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db.session import get_db
from app.core.security import decode_access_token
from app.domains.users import service

router = APIRouter(prefix="/app/users", tags=["users"])


@router.delete("/me", status_code=status.HTTP_200_OK)
async def delete_me(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
):
    """
    access 토큰만으로 회원 탈퇴
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing access token")

    token = authorization.replace("Bearer ", "")

    try:
        payload = decode_access_token(token)
        user_id = int(payload.get("sub"))
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid access token")

    try:
        await service.delete_user(db, user_id=user_id)
    except service.UserNotFound:
        # 이미 삭제된 경우도 멱등하게 처리
        pass

    return {"ok": True}