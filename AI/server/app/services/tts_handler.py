from __future__ import annotations

"""TTS 서비스 핸들러 모듈.

서버에서 사용할 TTS 엔진(GPT-SoVITS 등)을 설정 기반으로 초기화하고,
텍스트를 오디오 바이트로 합성하는 인터페이스를 제공한다.
"""

from typing import Optional

from app.core.config import settings
from app.services.tts_module import GPTSoVITSLocalEngine


class TTSHandler:
    """TTS 엔진 초기화 및 합성 요청을 처리하는 핸들러."""

    def __init__(self) -> None:
        """TTSHandler 인스턴스를 초기화한다."""

        self._engine: Optional[str] = None
        self._gpt: Optional[GPTSoVITSLocalEngine] = None
        self._format: str = "wav"
        self._top_p: float = 1.0
        self._temperature: float = 1.0
        self._repetition_penalty: float = 1.35
        self._seed: int = -1
        self._speed: float = 1.0

        self._text_lang: Optional[str] = None
        self._prompt_lang: Optional[str] = None
        self._prompt_text: Optional[str] = None
        self._reference_wav_path: Optional[str] = None

    @staticmethod
    def _empty_to_none(v: object) -> Optional[str]:
        """빈 문자열을 None으로 정규화한다.

        Args:
            v (object): 입력 값

        Returns:
            Optional[str]: None 또는 문자열
        """

        if v is None:
            return None
        if not isinstance(v, str):
            return str(v)
        return v if v.strip() else None

    @staticmethod
    def _preserve_empty(v: object) -> Optional[str]:
        """빈 문자열을 유지한 채로 문자열로 정규화한다.

        Args:
            v (object): 입력 값

        Returns:
            Optional[str]: None 또는 문자열
        """

        if v is None:
            return None
        if not isinstance(v, str):
            return str(v)
        return v

    def _ensure_configured(self) -> None:
        """엔진이 준비되었는지 확인하고, 필요하면 설정을 로드한다."""

        if self._engine is None:
            self.configure()

    def _get_gpt_engine(self) -> GPTSoVITSLocalEngine:
        """GPT-SoVITS 엔진을 반환하고, 준비되지 않았다면 예외를 발생시킨다."""

        self._ensure_configured()
        if self._engine != "gpt_sovits" or self._gpt is None:
            raise RuntimeError(f"Unsupported TTS engine: {self._engine!r}")
        return self._gpt

    def configure(self) -> None:
        """설정값을 기반으로 TTS 엔진을 구성한다.

        설정(`settings`, `settings.tts_param`)을 읽고 엔진 인스턴스를 초기화한다.

        Raises:
            RuntimeError: 지원하지 않는 엔진으로 설정된 경우
        """

        self._engine = settings.tts.TTS_ENGINE

        if settings.tts.FORMAT is not None:
            self._format = settings.tts.FORMAT
        if settings.tts.TOP_P is not None:
            self._top_p = float(settings.tts.TOP_P)
        if settings.tts.TEMPERATURE is not None:
            self._temperature = float(settings.tts.TEMPERATURE)
        if settings.tts.REPETITION_PENALTY is not None:
            self._repetition_penalty = float(settings.tts.REPETITION_PENALTY)
        if settings.tts.SEED is not None:
            self._seed = int(settings.tts.SEED)
        if settings.tts.SPEED is not None:
            self._speed = float(settings.tts.SPEED)

        if settings.tts.GPT_SOVITS_TEXT_LANG is not None:
            self._text_lang = self._empty_to_none(
                settings.tts.GPT_SOVITS_TEXT_LANG
            )
        if settings.tts.GPT_SOVITS_PROMPT_LANG is not None:
            self._prompt_lang = self._empty_to_none(
                settings.tts.GPT_SOVITS_PROMPT_LANG
            )
        # Allow explicitly empty prompt_text (""") to mean "no prompt".
        if settings.tts.GPT_SOVITS_PROMPT_TEXT is not None:
            self._prompt_text = self._preserve_empty(
                settings.tts.GPT_SOVITS_PROMPT_TEXT
            )
        if settings.tts.GPT_SOVITS_REFERENCE_WAV_PATH is not None:
            self._reference_wav_path = self._empty_to_none(
                settings.tts.GPT_SOVITS_REFERENCE_WAV_PATH
            )

        if self._engine == "gpt_sovits":
            # Conservative default: half precision only when using CUDA.
            is_half = bool(settings.DEVICE == "cuda")
            self._gpt = GPTSoVITSLocalEngine(
                model_root=settings.tts.GPT_SOVITS_MODEL_ROOT,
                preset=settings.tts.GPT_SOVITS_PRESET,
                device=settings.DEVICE,
                is_half=is_half,
            )
            return

        self._gpt = None
        raise RuntimeError(f"Unsupported TTS engine: {self._engine!r}")

    def load_model(self) -> None:
        """엔진 모델을 로드한다."""

        engine = self._get_gpt_engine()
        engine.load_model()

    def synthesize_to_bytes(self, text: str) -> bytes:
        """텍스트를 합성하여 오디오 bytes로 반환한다.

        Args:
            text (str): 합성할 텍스트

        Returns:
            bytes: 오디오 바이너리 데이터

        Raises:
            ValueError: 지원하지 않는 출력 포맷 요청 시
            RuntimeError: 엔진이 준비되지 않았거나 지원하지 않는 엔진일 때
        """

        engine = self._get_gpt_engine()

        fmt = (self._format or "wav").lower()
        if fmt != "wav":
            raise ValueError(
                f"Unsupported TTS format: {fmt!r} (only 'wav' is supported)"
            )

        return engine.synthesize_wav_bytes(
            text,
            reference_wav_path=self._reference_wav_path,
            prompt_text=self._prompt_text,
            prompt_lang=self._prompt_lang,
            text_lang=self._text_lang,
            top_p=self._top_p,
            temperature=self._temperature,
            repetition_penalty=self._repetition_penalty,
            seed=self._seed,
            speed_factor=self._speed,
        )


tts_service = TTSHandler()
