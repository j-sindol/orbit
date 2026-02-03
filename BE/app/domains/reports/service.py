import os
from datetime import date, datetime, time, timedelta, timezone
from uuid import uuid4

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, NotFoundError
from . import repository, schema

KST = timezone(timedelta(hours=9))
AI_DAILY_REPORT_PATH = "/api/v1/ai/reports/daily"


async def get_report(db: AsyncSession, device_id: int, target_date: date | None):
    report = await repository.get_latest_report(
        db, device_id=device_id, target_date=target_date
    )
    if not report:
        raise NotFoundError("Report not found.")

    return report


def _resolve_target_date(target_date: date | None) -> date:
    if target_date is not None:
        return target_date
    return datetime.now(tz=KST).date()


def _build_report_ts(target_date: date) -> datetime:
    today = datetime.now(tz=KST).date()
    if target_date == today:
        return datetime.now(tz=KST)
    return datetime.combine(target_date, time(0, 0), tzinfo=KST)


def _get_ai_base_url() -> str:
    base_url = os.getenv("AI_BASE_URL")
    if not base_url:
        raise AppError("AI_BASE_URL is not configured")
    return base_url.rstrip("/")


async def _request_daily_report(*, user_id: int, target_date: date) -> str:
    url = f"{_get_ai_base_url()}{AI_DAILY_REPORT_PATH}"
    payload = {
        "user_id": str(user_id),
        "request_id": str(uuid4()),
        "date": target_date.isoformat(),
        # ===========================================================
        "log_data": {},  # 실제 데이터 받는 순간 제일 먼저 수정 필요
        # ===========================================================
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(url, json=payload)
    except httpx.RequestError as exc:
        raise AppError(f"AI server request failed: {exc}") from exc

    if response.status_code >= 400:
        raise AppError(f"AI server error: status={response.status_code}")

    try:
        data = response.json()
    except ValueError as exc:
        raise AppError("AI server returned invalid JSON") from exc

    report_text = data.get("report_text")
    if not isinstance(report_text, str) or not report_text.strip():
        raise AppError("AI server returned empty report text")

    return report_text.strip()


async def create_report(
    db: AsyncSession, *, user_id: int, device_id: int, payload: schema.ReportCreate
):
    target_date = _resolve_target_date(payload.date)
    existing = await repository.get_latest_report(
        db, device_id=device_id, target_date=target_date
    )
    report_text = await _request_daily_report(user_id=user_id, target_date=target_date)
    ts = _build_report_ts(target_date)
    if existing:
        return await repository.update_report(
            db, report=existing, ts=ts, report_text=report_text
        )
    return await repository.create_report(
        db, device_id=device_id, ts=ts, report_text=report_text
    )
