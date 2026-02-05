import os
from datetime import date, datetime, time, timedelta, timezone
from uuid import uuid4

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, NotFoundError
from .model import Report
from . import repository, schema

KST = timezone(timedelta(hours=9))
AI_DAILY_REPORT_PATH = "/api/v1/ai/reports/daily"


# Report 조회
async def get_report(db: AsyncSession, device_id: int, target_date: date | None):
    report = await repository.get_latest_report(
        db, device_id=device_id, target_date=target_date
    )
    if not report:
        raise NotFoundError("Report not found.")
    return report


async def upsert_report(
    db: AsyncSession, *, user_id: int, device_id: int, payload: schema.ReportCreate
):
    # 생성 원하는 일자 설정 (API 요청시 포함)
    target_date = payload.date

    # 기존 리포트 있는지 확인
    existing = await repository.get_latest_report(
        db, device_id=device_id, target_date=target_date
    )

    # AI 서버 주소 확인 (현재 ENV로 하나, 추후 API로 설정)
    base_url = os.getenv("AI_BASE_URL")
    if not base_url:
        raise AppError("AI_BASE_URL is not configured")
    url = f"{base_url.rstrip('/')}{AI_DAILY_REPORT_PATH}"
    ai_payload = {
        "user_id": str(user_id),
        "date": target_date.isoformat(),
        # ===========================================================
        "log_data": {  # 임시 하드코딩
            "chat_history": [
                {
                    "user": "안녕",
                    "ai": "안녕!",
                    "date": "2026-02-05T01:43:23.022732+00:00",
                },
                {
                    "user": "오늘 뭐해?",
                    "ai": "뭐하고 싶어?",
                    "date": "2026-02-05T01:44:23.022732+00:00",
                },
            ],
            "image_caption": [
                {
                    "full_text": "아이가 두리번 거리고 있어요",
                    "date": "2026-02-05T01:42:23.022732+00:00",
                },
                {
                    "full_text": "아이가 웃고 있어요",
                    "date": "2026-02-05T01:45:23.022732+00:00",
                },
            ],
        },  # 실제 데이터 받는 순간 제일 먼저 수정 필요
        # ===========================================================
    }
    # AI 서버 요청 및 상태 확인
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(url, json=ai_payload)
    except httpx.RequestError as exc:
        raise AppError(f"AI server request failed: {exc}") from exc

    if response.status_code >= 400:
        raise AppError(f"AI server error: status={response.status_code}")

    try:
        data = response.json()
    except ValueError as exc:
        raise AppError("AI server returned invalid JSON") from exc

    # AI 서버로부터 응답받은 데이터 저장
    report_text = data.get("report_text")

    # 값 비면 저장 X
    if not isinstance(report_text, str) or not report_text.strip():
        raise AppError("AI server returned empty report text")
    report_text = report_text.strip()
    # 타임스탬프 설정 (오늘 아니면 타깃 일자로 설정)
    today = datetime.now(tz=KST).date()
    ts = (
        datetime.now(tz=KST)
        if target_date == today
        else datetime.combine(target_date, time(0, 0), tzinfo=KST)
    )

    # 이미 리포트 존재하면 업데이트
    if existing:
        existing.ts = ts
        existing.report_text = report_text
        await db.flush()
        return existing

    # 리포트 없으면 새로 생성
    report = Report(device_id=device_id, ts=ts, report_text=report_text)
    db.add(report)
    await db.flush()
    return report
