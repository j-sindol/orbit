from __future__ import annotations

import os

from app.core.config import settings
from app.services.llm_handler import llm_service
from app.services.stt_handler import STTHandler
from app.services.tts_handler import tts_service
from fastapi import FastAPI


def initialize_services(app: FastAPI) -> None:
    stt_param = getattr(settings, "stt_param", None)
    whisper_model_path = getattr(stt_param, "WHISPER_MODEL_PATH", "")
    whisper_compute_type = getattr(stt_param, "COMPUTE_TYPE", "")

    print(f"[CONFIG] DEVICE={settings.DEVICE}")
    print(f"[CONFIG] CUDA_VISIBLE_DEVICES={settings.CUDA_VISIBLE_DEVICES!r}")
    print(f"[CONFIG] WHISPER_MODEL_PATH={whisper_model_path}")
    print(f"[CONFIG] WHISPER_COMPUTE_TYPE={whisper_compute_type}")

    if getattr(settings, "CUDA_VISIBLE_DEVICES", ""):
        os.environ["CUDA_VISIBLE_DEVICES"] = settings.CUDA_VISIBLE_DEVICES

    print("🚀 Loading AI Models...")

    stt_service = STTHandler()
    stt_service.configure(
        model_path=whisper_model_path or settings.WHISPER_MODEL_PATH,
        device=settings.DEVICE,
        compute_type=whisper_compute_type or settings.COMPUTE_TYPE,
    )
    stt_service.load_model()
    app.state.stt_service = stt_service
    print(f"[STT] model_path={getattr(stt_service, 'model_path', None)}")
    print(f"[STT] load_error={getattr(stt_service, '_load_error', None)}")
    print(f"[STT] model={getattr(stt_service, 'model', None)}")

    if hasattr(tts_service, "load_model"):
        tts_service.load_model()

    if hasattr(llm_service, "configure"):
        llm_service.configure()

    print("✅ All Models Loaded Successfully!")
