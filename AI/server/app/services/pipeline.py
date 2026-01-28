from app.api.schemas import ChatRequest, ChatResponse
from app.services.llm_chat_history import append_exchange, load_recent
from app.services.llm_handler import LLMHandler
from app.services.stt_handler import STTHandler
from app.services.tts_handler import tts_service
from app.utils.data_utils import base64_to_bytesio, bytes_to_base64


async def process_chat(
    request: ChatRequest, stt_service: STTHandler, llm_service: LLMHandler
) -> ChatResponse:
    """
    오디오 입력 - LLM - 오디오 생성 프로세스

    Args:
        request (ChatRequest): 사용자 입력 ex) {"request_id": "1", "audio_data": "base64_audio_data"}
        stt_service (STTHandler): STT 핸들러
        llm_service (LLMHandler): LLM 핸들러

    Returns:
        ChatResponse: AI 응답 ex) {"request_id": "1", "user_text": "안녕", "ai_text": "안녕하세요", "audio_data": "base64_audio_data"}
    """
    # 1. Decode (Base64 -> BytesIO)
    audio_file_obj = base64_to_bytesio(request.audio_data)

    user_text = stt_service.transcribe(audio_file_obj)

    history = load_recent(limit=5)
    messages = []
    for item in history:
        messages.append(("user", item["user"]))
        messages.append(("assistant", item["ai"]))
    messages.append(("user", user_text))

    ai_text = await llm_service.generate_response(user_text, messages=messages)
    append_exchange(user_text, ai_text)
    # ai_text = "테스트: 코코의 대답 (LLM 결과)"

    # 4. TTS (Text -> Bytes)
    tts_bytes = tts_service.synthesize_to_bytes(ai_text)

    # 5. Encode (Bytes -> Base64)
    output_base64 = bytes_to_base64(tts_bytes)

    return ChatResponse(
        request_id=request.request_id,
        user_text=user_text,
        ai_text=ai_text,
        audio_data=output_base64,
    )
