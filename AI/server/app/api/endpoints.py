from app.api.reports import router as reports_router
from app.api.schemas import ChatRequest, ChatResponse
from app.services.llm_handler import LLMHandler
from app.services.pipeline import process_chat
from app.services.stt_handler import STTHandler
from fastapi import APIRouter, Depends, HTTPException, Request

router = APIRouter()
router.include_router(reports_router)


def get_stt_service(request: Request) -> STTHandler:
    stt_service = getattr(request.app.state, "stt_service", None)
    if stt_service is None:
        raise HTTPException(
            status_code=503, detail="STT service is not initialized"
        )
    return stt_service


def get_llm_service(request: Request) -> LLMHandler:
    llm_service = getattr(request.app.state, "llm_service", None)
    if llm_service is None:
        raise HTTPException(
            status_code=503, detail="LLM service is not initialized"
        )
    return llm_service


@router.post("/chat/process", response_model=ChatResponse)
async def chat_process(
    request: ChatRequest,
    stt_service: STTHandler = Depends(get_stt_service),
    llm_service: LLMHandler = Depends(get_llm_service),
):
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
        response = await process_chat(
            request,
            stt_service=stt_service,
            llm_service=llm_service,
        )
        return response
    except Exception as e:
        # 에러 발생 시 500 반환 (실제 운영 시에는 로깅 추가 필요)
        print(f"Error processing chat: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
