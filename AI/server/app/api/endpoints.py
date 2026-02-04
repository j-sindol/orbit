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
from app.services.long_term_memory import memory_service
from app.services.pipeline import process_chat
from app.services.stt_handler import STTHandler
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse

router = APIRouter()
router.include_router(reports_router)
router.include_router(image_router)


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


def get_chat_history_repo(request: Request):
    chat_repo = getattr(request.app.state, "chat_history_repo", None)
    if chat_repo is None:
        raise HTTPException(
            status_code=503,
            detail="Chat history repository is not initialized",
        )
    return chat_repo


def _messages_from_history_pairs(
    history: object, *, max_pairs: int = 20
) -> list[tuple[str, str]]:
    """
    history expected format:
      [{"user": "...", "ai": "..."}, ...]
    """
    if not isinstance(history, list):
        return []

    pairs = history[-max_pairs:]
    messages: list[tuple[str, str]] = []
    for item in pairs:
        if not isinstance(item, dict):
            continue

        user = item.get("user")
        ai = item.get("ai")

        if isinstance(user, str):
            user = user.strip()
            if user:
                messages.append(("user", user))

        if isinstance(ai, str):
            ai = ai.strip()
            if ai:
                messages.append(("assistant", ai))

    return messages


@router.post("/chat/text_process", response_model=TextChatResponse)
async def chat_text_process(
    request: TextChatRequest,
    llm_service: LLMHandler = Depends(get_llm_service),
    chat_repo=Depends(get_chat_history_repo),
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
        device_id = request.device_id or "local"

        incoming_history = request.history
        if incoming_history is not None:
            messages = _messages_from_history_pairs(incoming_history)
        else:
            history = chat_repo.load_recent_by_device(
                device_id=device_id, limit=5
            )
            messages = _messages_from_history_pairs(history)

        messages.append(("user", request.user_text))

        system_instruction = await memory_service.build_system_instruction(
            base_system_instruction=getattr(
                llm_service, "system_instruction", ""
            ),
            device_id=device_id,
            user_text=request.user_text,
            llm_service=llm_service,
        )

        ai_text = await llm_service.generate_response(
            request.user_text,
            messages=messages,
            system_instruction=system_instruction,
        )
        ai_text = ai_text if isinstance(ai_text, str) else ""
        chat_repo.append_exchange(
            request.user_text, ai_text, device_id=device_id
        )

        await memory_service.maybe_summarize_and_store(
            device_id=device_id,
            llm_service=llm_service,
            chunk_exchanges=5,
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
    request: TextChatRequest,
    llm_service: LLMHandler = Depends(get_llm_service),
    chat_repo=Depends(get_chat_history_repo),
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
    device_id = request.device_id or "local"

    incoming_history = request.history
    if incoming_history is not None:
        messages = _messages_from_history_pairs(incoming_history)
    else:
        history = chat_repo.load_recent_by_device(device_id=device_id, limit=5)
        messages = _messages_from_history_pairs(history)
    messages.append(("user", request.user_text))

    system_instruction = await memory_service.build_system_instruction(
        base_system_instruction=getattr(llm_service, "system_instruction", ""),
        device_id=device_id,
        user_text=request.user_text,
        llm_service=llm_service,
    )

    async def event_iter():
        full_text = ""
        emitted_any = False
        try:
            if not hasattr(llm_service, "generate_response_stream"):
                ai_text = ""
            else:
                for sentence in llm_service.generate_response_stream(
                    request.user_text,
                    messages=messages,
                    system_instruction=system_instruction,
                ):
                    if not emitted_any:
                        emitted_any = True
                    if full_text and (not full_text.endswith((" ", "\n"))):
                        full_text += " "
                    full_text += sentence
                    payload = json.dumps(
                        {"type": "sentence", "text": sentence},
                        ensure_ascii=False,
                    )
                    yield f"data: {payload}\n\n"

                ai_text = full_text

            chat_repo.append_exchange(
                request.user_text, ai_text, device_id=device_id
            )

            await memory_service.maybe_summarize_and_store(
                device_id=device_id,
                llm_service=llm_service,
                chunk_exchanges=5,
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
    chat_repo=Depends(get_chat_history_repo),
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
            chat_repo=chat_repo,
        )
        return response
    except Exception as e:
        # 에러 발생 시 500 반환 (실제 운영 시에는 로깅 추가 필요)
        print(f"Error processing chat: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
