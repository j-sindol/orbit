# app/domains/reports/router.py
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db.session import get_db
from app.api.dependencies import get_current_user
from app.core.exceptions import AuthenticationError
from app.domains.users.model import User
from . import service, schema

router = APIRouter(prefix="/app/reports", tags=["reports"])

# 데일리 리포트 생성 요청
# @router.post("", response_model=schema.DeviceRead, status_code=status.HTTP_201_CREATED)
# async def create_device(payload: schema.DeviceCreate, db: AsyncSession = Depends(get_db)):
#     return await service.create_device(db, payload)


# 데일리 리포트 조회
@router.get("", response_model=schema.ReportRead)
async def get_report(
    date: date | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.device_id is None:
        raise AuthenticationError("Not authorized for this device.")
    return await service.get_report(db, current_user.device_id, date)
