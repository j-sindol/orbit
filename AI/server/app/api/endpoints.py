from app.api.reports import router as reports_router
from app.api.schemas import ChatRequest, ChatResponse
from app.services.pipeline import process_chat
from fastapi import APIRouter, HTTPException

router = APIRouter()
router.include_router(reports_router)


@router.post("/chat/process", response_model=ChatResponse)
async def chat_process(request: ChatRequest):
    """
    _summary_

    Args:
        request (ChatRequest): _description_

    Raises:
        HTTPException: _description_

    Returns:
        _type_: _description_
    """
    try:
        # 전체 AI 파이프라인 실행 (STT -> LLM -> TTS)
        response = await process_chat(request)
        return response
    except Exception as e:
        # 에러 발생 시 500 반환 (실제 운영 시에는 로깅 추가 필요)
        print(f"Error processing chat: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
