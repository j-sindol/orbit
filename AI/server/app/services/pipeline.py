"""Chat pipeline service.

This module orchestrates the end-to-end flow:
Base64 audio -> STT -> LLM -> TTS -> Base64 audio.
"""

import logging
from datetime import datetime, timezone
from typing import Dict, List, Literal, Optional, Tuple

from app.api.schemas import ChatRequest, ChatResponse
from app.services.llm_handler import LLMHandler
from app.services.long_term_memory import memory_service
from app.services.stt_handler import STTHandler
from app.services.tts_handler import tts_service
from app.utils.data_utils import base64_to_bytesio, bytes_to_base64

logger = logging.getLogger(__name__)


async def process_chat(
    request: ChatRequest,
    stt_service: STTHandler,
    llm_service: LLMHandler,
    *,
    received_at: Optional[str] = None,
) -> ChatResponse:
    """Run the audio chat pipeline.

    Args:
        request: Incoming request payload.
        stt_service: STT handler.
        llm_service: LLM handler.
        received_at: Optional request timestamp (ISO8601).

    Returns:
        ChatResponse: AI response with synthesized audio in Base64.
    """
    resolved_received_at = (
        received_at
        if isinstance(received_at, str) and received_at
        else datetime.now(timezone.utc).isoformat()
    )

    # 1. Decode (Base64 -> BytesIO)
    audio_file_obj = base64_to_bytesio(request.audio_data)

    user_text = stt_service.transcribe(audio_file_obj)

    device_id = request.user_id or "local"
    history: List[Dict[str, str]] = []
    messages: List[Tuple[Literal["user", "assistant"], str]] = []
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
    logger.debug("system_instruction resolved: %s", system_instruction)
    ai_text = await llm_service.generate_response(
        user_text,
        messages=messages,
        system_instruction=system_instruction,
    )

    await memory_service.extract_and_store(
        device_id=device_id,
        llm_service=llm_service,
        recent_history=history,
        user_text=user_text,
        ai_text=ai_text,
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
