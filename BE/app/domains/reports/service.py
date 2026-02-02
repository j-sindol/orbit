from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from . import repository


async def get_report(
    db: AsyncSession, device_id: int, target_date: date | None
):
    report = await repository.get_latest_report(
        db, device_id=device_id, target_date=target_date
    )
    if not report:
        raise NotFoundError("Report not found.")

    return report
