import io
import os
from typing import Optional

from app.core.config import settings

# from faster_whisper import WhisperModel


try:
    from faster_whisper import WhisperModel  # type: ignore
except Exception:
    WhisperModel = None


class STTHandler:
    def __init__(
        self,
        model_path: Optional[str] = None,
        device: Optional[str] = None,
        compute_type: str = "float16",
        language: str = "ko",
    ):
        self.model_path = model_path or settings.WHISPER_MODEL_PATH

        if getattr(settings, "CUDA_VISIBLE_DEVICES", ""):
            os.environ["CUDA_VISIBLE_DEVICES"] = settings.CUDA_VISIBLE_DEVICES

        self.device = device or getattr(settings, "DEVICE", "cuda")
        self.compute_type = compute_type
        self.language = language
        self.model = None
        self._load_error: Optional[str] = None

    def load_model(self) -> None:
        if WhisperModel is None:
            self._load_error = "faster-whisper is not installed"
            return

        try:
            self.model = WhisperModel(
                self.model_path,
                device=self.device,
                compute_type=self.compute_type,
            )
            self._load_error = None
        except Exception as e:
            self.model = None
            self._load_error = str(e)
            return

    def transcribe(self, audio_file_obj: io.BytesIO) -> str:
        # TODO: faster-whisper 구현
        # segments, _ = self.model.transcribe(audio_file_obj, language="ko")
        if self.model is None:
            return "테스트: 아이가 한 말 (STT 결과)"

        try:
            audio_file_obj.seek(0)
            segments, _info = self.model.transcribe(
                audio_file_obj, language=self.language
            )
            texts = []
            for s in segments:
                if getattr(s, "text", None):
                    texts.append(s.text)
            text = " ".join(t.strip() for t in texts if t and t.strip())
            return text
        except Exception:
            return "테스트: 아이가 한 말 (STT 결과)"


stt_service = STTHandler()
