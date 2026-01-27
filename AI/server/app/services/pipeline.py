from app.api.schemas import ChatRequest, ChatResponse
from app.services.llm_handler import llm_service
from app.services.stt_handler import STTHandler
from app.services.tts_handler import tts_service
from app.utils.data_utils import base64_to_bytesio, bytes_to_base64


async def process_chat(
    request: ChatRequest, stt_service: STTHandler
) -> ChatResponse:
    # 1. Decode (Base64 -> BytesIO)
    audio_file_obj = base64_to_bytesio(request.audio_data)

    # 2. STT (In-Memory)
    user_text = stt_service.transcribe(audio_file_obj)

    # 3. LLM
    ai_text = await llm_service.generate_response(user_text)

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
