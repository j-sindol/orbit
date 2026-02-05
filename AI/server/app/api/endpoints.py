import json
from datetime import datetime, timezone

from app.api.image_endpoints import router as image_router
from app.api.reports import router as reports_router
from app.api.schemas import (
    ChatRequest,
    ChatResponse,
    TextChatRequest,
    TextChatResponse,
)
from app.services.llm_handler import LLMHandler
from app.services.pipeline import process_chat
from app.services.stt_handler import STTHandler
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse

try:
    from app.services.long_term_memory import memory_service as _memory_service
except Exception:
    _memory_service = None

router = APIRouter()
router.include_router(reports_router)
router.include_router(image_router)


def _effective_device_id(request: TextChatRequest) -> str:
    device_id = getattr(request, "device_id", None)
    if isinstance(device_id, str) and device_id:
        return device_id
    return "local"


def _messages_from_history_pairs(history: object) -> list[tuple[str, str]]:
    if not isinstance(history, list):
        return []
    out: list[tuple[str, str]] = []
    for item in history:
        if not isinstance(item, dict):
            continue
        user = item.get("user")
        ai = item.get("ai")
        if isinstance(user, str) and isinstance(ai, str):
            out.append(("user", user))
            out.append(("assistant", ai))
    return out


def _get_chat_history_repo(request: Request):
    repo = getattr(request.app.state, "chat_history_repo", None)
    if repo is None:
        raise HTTPException(
            status_code=503, detail="chat_history_repo is not initialized"
        )
    return repo


def _normalize_history_items(history: object) -> list[dict]:
    if not isinstance(history, list):
        return []
    out: list[dict] = []
    for x in history:
        if isinstance(x, dict):
            out.append(x)
            continue
        dump = getattr(x, "model_dump", None)
        if callable(dump):
            try:
                d = dump()
            except Exception:
                continue
            if isinstance(d, dict):
                out.append(d)
    return out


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


@router.post("/chat/text_process", response_model=TextChatResponse)
async def chat_text_process(
    request_ctx: Request,
    request: TextChatRequest,
    llm_service: LLMHandler = Depends(get_llm_service),
):
    """
    멀티턴 테스트용 텍스트 입력 라우터

    Args:
        request (TextChatRequest): 사용자 입력 ex) {"user_text": "안녕"}
        llm_service (LLMHandler, optional): LLM 핸들러. Defaults to Depends(get_llm_service).

    Raises:
        HTTPException: LLM 핸들러가 초기화되지 않았을 때 발생

    Returns:
        TextChatResponse: AI 응답 ex) {"user_text": "안녕", "ai_text": "안녕하세요"}
    """
    try:
        received_at = datetime.now(timezone.utc).isoformat()
        device_id = _effective_device_id(request)
        repo = _get_chat_history_repo(request_ctx)

        incoming_history = _normalize_history_items(
            getattr(request, "history", None)
        )

        messages = _messages_from_history_pairs(
            incoming_history
            if incoming_history
            else repo.load_recent_by_device(device_id=device_id, limit=5)
        )
        messages.append(("user", request.user_text))

        base_system_instruction = getattr(
            llm_service, "system_instruction", ""
        )
        system_instruction = base_system_instruction
        if _memory_service is not None:
            system_instruction = (
                await _memory_service.build_system_instruction(
                    base_system_instruction=base_system_instruction,
                    device_id=device_id,
                    user_text=request.user_text,
                    llm_service=llm_service,
                )
            )

        ai_text = await llm_service.generate_response(
            request.user_text,
            messages=messages,
            system_instruction=system_instruction,
        )
        repo.append_exchange(request.user_text, ai_text, device_id=device_id)

        if _memory_service is not None:
            await _memory_service.extract_and_store(
                device_id=device_id,
                llm_service=llm_service,
                recent_history=incoming_history,
                user_text=request.user_text,
                ai_text=ai_text,
            )

        responded_at = datetime.now(timezone.utc).isoformat()
        return TextChatResponse(
            received_at=received_at,
            responded_at=responded_at,
            user_text=request.user_text,
            ai_text=ai_text,
        )
    except Exception as e:
        print(f"Error processing text chat: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat/text_stream")
async def chat_text_stream(
    request_ctx: Request,
    request: TextChatRequest,
    llm_service: LLMHandler = Depends(get_llm_service),
):
    """
    멀티턴 테스트용 텍스트 입력 라우터 (스트리밍)

    Args:
        request (TextChatRequest): 사용자 입력 ex) {"user_text": "안녕"}
        llm_service (LLMHandler, optional): LLM 핸들러. Defaults to Depends(get_llm_service).

    Returns:
        StreamingResponse: AI 응답

    Yields:
        _type_: _description_
    """
    received_at = datetime.now(timezone.utc).isoformat()
    device_id = _effective_device_id(request)
    repo = _get_chat_history_repo(request_ctx)

    incoming_history = _normalize_history_items(
        getattr(request, "history", None)
    )

    messages = _messages_from_history_pairs(
        incoming_history
        if incoming_history
        else repo.load_recent_by_device(device_id=device_id, limit=5)
    )
    messages.append(("user", request.user_text))

    if _memory_service is None:
        system_instruction = getattr(llm_service, "system_instruction", "")
    else:
        system_instruction = await _memory_service.build_system_instruction(
            base_system_instruction=getattr(
                llm_service, "system_instruction", ""
            ),
            device_id=device_id,
            user_text=request.user_text,
            llm_service=llm_service,
        )

    async def event_iter():
        full_text = ""
        try:
            if not hasattr(llm_service, "generate_response_stream"):
                ai_text = ""
            else:
                for sentence in llm_service.generate_response_stream(
                    request.user_text,
                    messages=messages,
                    system_instruction=system_instruction,
                ):
                    if full_text and (not full_text.endswith((" ", "\n"))):
                        full_text += " "
                    full_text += sentence
                    payload = json.dumps(
                        {"type": "sentence", "text": sentence},
                        ensure_ascii=False,
                    )
                    yield f"data: {payload}\n\n"

                ai_text = full_text

            repo.append_exchange(
                request.user_text, ai_text, device_id=device_id
            )

            if _memory_service is not None:
                await _memory_service.extract_and_store(
                    device_id=device_id,
                    llm_service=llm_service,
                    recent_history=incoming_history,
                    user_text=request.user_text,
                    ai_text=ai_text,
                )
            responded_at = datetime.now(timezone.utc).isoformat()
            payload = json.dumps(
                {
                    "type": "done",
                    "received_at": received_at,
                    "responded_at": responded_at,
                },
                ensure_ascii=False,
            )
            yield f"data: {payload}\n\n"
        except Exception as e:
            payload = json.dumps(
                {"type": "error", "detail": str(e)},
                ensure_ascii=False,
            )
            yield f"data: {payload}\n\n"

    return StreamingResponse(event_iter(), media_type="text/event-stream")


@router.post("/chat/process", response_model=ChatResponse)
async def chat_process(
    request: ChatRequest,
    stt_service: STTHandler = Depends(get_stt_service),
    llm_service: LLMHandler = Depends(get_llm_service),
):
    """
    오디오 입력 - LLM - 오디오 생성 프로세스 라우터

    Args:
        request (ChatRequest): 사용자 입력 ex) {"audio_data": "base64_audio_data"}

    Raises:
        HTTPException: LLM 핸들러가 초기화되지 않았을 때 발생

    Returns:
        ChatResponse: AI 응답 ex) {"user_text": "안녕", "ai_text": "안녕하세요", "audio_data": "base64_audio_data"}
    """
    try:
        received_at = datetime.now(timezone.utc).isoformat()
        # 전체 AI 파이프라인 실행 (STT -> LLM -> TTS)
        response = await process_chat(
            request,
            stt_service=stt_service,
            llm_service=llm_service,
            received_at=received_at,
        )
        return response
    except Exception as e:
        # 에러 발생 시 500 반환 (실제 운영 시에는 로깅 추가 필요)
        print(f"Error processing chat: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
