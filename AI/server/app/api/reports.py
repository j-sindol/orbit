from app.api.schemas import DailyReportRequest, DailyReportResponse
from app.services.daily_report import generate_daily_report_text
from fastapi import APIRouter, HTTPException, Request

router = APIRouter()


@router.post("/reports/daily", response_model=DailyReportResponse)
async def create_daily_report(
    payload: DailyReportRequest,
    request: Request,
) -> DailyReportResponse:
    llm_service = getattr(request.app.state, "llm_service", None)
    if llm_service is None:
        raise HTTPException(
            status_code=503, detail="LLM service is not initialized"
        )

    report_text = await generate_daily_report_text(
        user_id=payload.user_id,
        date=payload.date,
        llm_service=llm_service,
        log_data=payload.log_data,
    )

    return DailyReportResponse(
        request_id=payload.request_id,
        user_id=payload.user_id,
        date=payload.date,
        report_text=report_text,
    )
