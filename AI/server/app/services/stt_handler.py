import io
from dataclasses import dataclass
from typing import Optional

# from faster_whisper import WhisperModel


try:
    from faster_whisper import WhisperModel  # type: ignore
except Exception:
    WhisperModel = None


@dataclass
class STTErrorState:
    stage: str = "init"
    message: Optional[str] = None

    def clear(self) -> None:
        self.message = None

    def set_error(self, stage: str, message: str) -> None:
        self.stage = stage
        self.message = message


class STTHandler:
    def __init__(
        self,
        model_path: Optional[str] = None,
        device: Optional[str] = None,
        compute_type: Optional[str] = "float16",
        language: str = "ko",
    ):
        self.model_path = model_path
        self.device = device
        self.compute_type = compute_type
        self.language = language
        self.model = None
        self.status = STTErrorState(stage="init")

    @property
    def _load_error(self) -> Optional[str]:
        return self.status.message

    def configure(
        self,
        *,
        model_path: Optional[str] = None,
        device: Optional[str] = None,
        compute_type: Optional[str] = None,
        language: Optional[str] = None,
    ) -> None:
        if model_path is not None:
            self.model_path = model_path
        if device is not None:
            self.device = device
        if compute_type is not None:
            self.compute_type = compute_type
        if language is not None:
            self.language = language

    def load_model(self) -> None:
        if WhisperModel is None:
            self.status.set_error(
                "load_model", "faster-whisper is not installed"
            )
            return

        if not self.model_path:
            self.status.set_error("load_model", "model_path is empty")
            return

        try:
            device = self.device or "cuda"
            compute_type = self.compute_type or "float16"
            self.model = WhisperModel(
                self.model_path,
                device=device,
                compute_type=compute_type,
            )
            self.status.clear()
        except Exception as e:
            self.model = None
            self.status.set_error("load_model", str(e))
            return

    def transcribe(self, audio_file_obj: io.BytesIO) -> str:
        # TODO: faster-whisper 구현
        # segments, _ = self.model.transcribe(audio_file_obj, language="ko")
        if self.model is None:
            self.status.set_error("transcribe", "model is not loaded")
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
            self.status.set_error("transcribe", "transcribe failed")
            return "테스트: 아이가 한 말 (STT 결과)"
