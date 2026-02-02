from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .model import Report


KST = timezone(timedelta(hours=9))


def _kst_day_range(target_date: date) -> tuple[datetime, datetime]:
    start = datetime(
        target_date.year,
        target_date.month,
        target_date.day,
        tzinfo=KST,
    )
    end = start + timedelta(days=1)
    return start, end


# 현재 중복 생성이 가능해서 일단 제일 최신 것만 가져오도록 함
async def get_latest_report(
    db: AsyncSession, *, device_id: int, target_date: date | None
) -> Report | None:
    stmt = select(Report).where(Report.device_id == device_id)

    if target_date is not None:
        start, end = _kst_day_range(target_date)
        stmt = stmt.where(Report.ts >= start, Report.ts < end)

    stmt = stmt.order_by(Report.ts.desc(), Report.id.desc()).limit(1)
    res = await db.execute(stmt)
    return res.scalar_one_or_none()
