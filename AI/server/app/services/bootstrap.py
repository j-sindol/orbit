from __future__ import annotations

from app.core.config import settings
from app.services.llm_handler import llm_service
from app.services.stt_handler import stt_service
from app.services.tts_handler import tts_service


def initialize_services() -> None:
    print(f"[CONFIG] DEVICE={settings.DEVICE}")
    print(f"[CONFIG] CUDA_VISIBLE_DEVICES={settings.CUDA_VISIBLE_DEVICES!r}")
    print(f"[CONFIG] WHISPER_MODEL_PATH={settings.WHISPER_MODEL_PATH}")

    print("🚀 Loading AI Models...")

    if hasattr(stt_service, "load_model"):
        stt_service.load_model()
        print(f"[STT] model_path={getattr(stt_service, 'model_path', None)}")
        print(f"[STT] load_error={getattr(stt_service, '_load_error', None)}")
        print(f"[STT] model={getattr(stt_service, 'model', None)}")

    if hasattr(tts_service, "load_model"):
        tts_service.load_model()

    if hasattr(llm_service, "configure"):
        llm_service.configure()

    print("✅ All Models Loaded Successfully!")
