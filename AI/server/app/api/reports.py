from app.api.schemas import DailyReportRequest, DailyReportResponse
from fastapi import APIRouter

router = APIRouter()


@router.post("/reports/daily", response_model=DailyReportResponse)
async def create_daily_report(request: DailyReportRequest) -> DailyReportResponse:
    return DailyReportResponse(
        request_id=request.request_id,
        user_id=request.user_id,
        date=request.date,
        report_text="테스트: 일일 요약 리포트 (LLM 결과)",
    )
