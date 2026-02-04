from __future__ import annotations

import os

from app.core.config import settings
from app.services.chat_history_repo import FileChatHistoryRepository
from app.services.llm_handler import llm_service
from app.services.stt_handler import STTHandler
from app.services.tts_handler import tts_service
from fastapi import FastAPI


def initialize_services(app: FastAPI) -> None:
    print(f"[CONFIG] DEVICE={settings.DEVICE}")
    print(f"[CONFIG] CUDA_VISIBLE_DEVICES={settings.CUDA_VISIBLE_DEVICES!r}")
    print(f"[CONFIG] WHISPER_MODEL_PATH={settings.stt.WHISPER_MODEL_PATH}")
    print(f"[CONFIG] WHISPER_COMPUTE_TYPE={settings.stt.COMPUTE_TYPE}")

    print(f"[CONFIG] LLM_MODEL_NAME={settings.llm.LLM_MODEL_NAME}")
    print(f"[CONFIG] LLM_BASE_URL={settings.llm.BASE_URL}")
    print(f"[CONFIG] LLM_SYSTEM_INSTRUCTION={settings.llm.SYSTEM_INSTRUCTION}")

    if getattr(settings, "CUDA_VISIBLE_DEVICES", ""):
        os.environ["CUDA_VISIBLE_DEVICES"] = settings.CUDA_VISIBLE_DEVICES

    print("🚀 Loading AI Models...")

    stt_service = STTHandler()
    stt_service.configure(
        model_path=settings.stt.WHISPER_MODEL_PATH,
        device=settings.DEVICE,
        compute_type=settings.stt.COMPUTE_TYPE,
    )
    stt_service.load_model()
    app.state.stt_service = stt_service
    print(f"[STT] model_path={getattr(stt_service, 'model_path', None)}")
    print(f"[STT] load_error={getattr(stt_service, '_load_error', None)}")
    print(f"[STT] model={getattr(stt_service, 'model', None)}")

    tts_service.configure()
    tts_service.load_model()

    llm_service.configure(
        api_key=settings.GOOGLE_API_KEY,
        llm_model_name=settings.llm.LLM_MODEL_NAME,
        base_url=settings.llm.BASE_URL,
        system_instruction=settings.llm.SYSTEM_INSTRUCTION,
    )

    app.state.llm_service = llm_service

    app.state.chat_history_repo = FileChatHistoryRepository()

    print("✅ All Models Loaded Successfully!")
