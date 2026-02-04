from datetime import datetime, timezone
from typing import Optional

from app.api.schemas import ChatRequest, ChatResponse
from app.services.chat_history_repo import FileChatHistoryRepository
from app.services.llm_handler import LLMHandler
from app.services.long_term_memory import memory_service
from app.services.stt_handler import STTHandler
from app.services.tts_handler import tts_service
from app.utils.data_utils import base64_to_bytesio, bytes_to_base64


async def process_chat(
    request: ChatRequest,
    stt_service: STTHandler,
    llm_service: LLMHandler,
    *,
    received_at: Optional[str] = None,
    chat_repo: object = None,
) -> ChatResponse:
    """
    오디오 입력 - LLM - 오디오 생성 프로세스

    Args:
        request (ChatRequest): 사용자 입력 ex) {"audio_data": "base64_audio_data"}
        stt_service (STTHandler): STT 핸들러
        llm_service (LLMHandler): LLM 핸들러

    Returns:
        ChatResponse: AI 응답 ex) {"user_text": "안녕", "ai_text": "안녕하세요", "audio_data": "base64_audio_data"}
    """
    resolved_received_at = (
        received_at
        if isinstance(received_at, str) and received_at
        else datetime.now(timezone.utc).isoformat()
    )

    # 1. Decode (Base64 -> BytesIO)
    audio_file_obj = base64_to_bytesio(request.audio_data)

    user_text = stt_service.transcribe(audio_file_obj)

    device_id = request.device_id or "local"

    repo = chat_repo if chat_repo is not None else FileChatHistoryRepository()

    history = repo.load_recent_by_device(device_id=device_id, limit=5)
    messages = []
    for item in history:
        messages.append(("user", item["user"]))
        messages.append(("assistant", item["ai"]))
    messages.append(("user", user_text))

    system_instruction = await memory_service.build_system_instruction(
        base_system_instruction=getattr(llm_service, "system_instruction", ""),
        device_id=device_id,
        user_text=user_text,
        llm_service=llm_service,
    )
    print(system_instruction)
    ai_text = await llm_service.generate_response(
        user_text,
        messages=messages,
        system_instruction=system_instruction,
    )
    ai_text = ai_text if isinstance(ai_text, str) else ""
    repo.append_exchange(user_text, ai_text, device_id=device_id)

    await memory_service.maybe_summarize_and_store(
        device_id=device_id,
        llm_service=llm_service,
        chunk_exchanges=5,
    )
    # ai_text = "테스트: 코코의 대답 (LLM 결과)"

    # 4. TTS (Text -> Bytes)
    tts_bytes = tts_service.synthesize_to_bytes(ai_text)

    # 5. Encode (Bytes -> Base64)
    output_base64 = bytes_to_base64(tts_bytes)

    responded_at = datetime.now(timezone.utc).isoformat()

    return ChatResponse(
        received_at=resolved_received_at,
        responded_at=responded_at,
        user_text=user_text,
        ai_text=ai_text,
        audio_data=output_base64,
    )
