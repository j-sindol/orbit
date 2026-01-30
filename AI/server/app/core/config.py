from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from pydantic import AliasChoices, BaseModel, Field, field_validator
from pydantic.fields import FieldInfo
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic_settings.sources import PydanticBaseSettingsSource

try:
    import yaml  # type: ignore
except Exception:  # pragma: no cover
    yaml = None


def _resolve_path_from_server_root(v: str) -> str:
    if not v:
        return v

    p = Path(v)
    if p.is_absolute():
        return str(p)

    server_root = Path(__file__).resolve().parents[2]
    return str((server_root / p).resolve())


class YamlConfigSettingsSource(PydanticBaseSettingsSource):
    def __init__(self, settings_cls: type[BaseSettings], yaml_path: Path):
        super().__init__(settings_cls)
        self.yaml_path = yaml_path
        self._cached: Optional[Dict[str, Any]] = None

    def _normalize(self, obj: Any) -> Any:
        if isinstance(obj, dict):
            normalized: Dict[Any, Any] = {}
            for k, v in obj.items():
                nk = k.upper() if isinstance(k, str) else k
                normalized[nk] = self._normalize(v)
            return normalized
        if isinstance(obj, list):
            return [self._normalize(v) for v in obj]
        return obj

    def _read_yaml(self) -> Dict[str, Any]:
        if self._cached is not None:
            return self._cached

        if yaml is None:
            self._cached = {}
            return self._cached
        if not self.yaml_path.exists():
            self._cached = {}
            return self._cached

        data = yaml.safe_load(self.yaml_path.read_text(encoding="utf-8"))
        if data is None or not isinstance(data, dict):
            self._cached = {}
            return self._cached

        normalized = self._normalize(data)
        self._cached = normalized if isinstance(normalized, dict) else {}
        return self._cached

    def get_field_value(
        self, field: FieldInfo, field_name: str
    ) -> Tuple[Any, str, bool]:
        data = self._read_yaml()
        key = field_name.upper()
        if key in data:
            return data[key], key, False
        return None, key, False

    def __call__(self) -> Dict[str, Any]:
        return self._read_yaml()


class STTParams(BaseModel):
    WHISPER_MODEL_PATH: str = ""
    COMPUTE_TYPE: str = "float16"

    @field_validator("WHISPER_MODEL_PATH")
    @classmethod
    def _resolve_paths_from_server_root(cls, v: str) -> str:
        return _resolve_path_from_server_root(v)


class LLMParams(BaseModel):
    LLM_MODEL_NAME: str = ""
    BASE_URL: str = ""
    SYSTEM_INSTRUCTION: str = ""


class TTSParams(BaseModel):
    TTS_CHECKPOINT_PATH: Optional[str] = None
    TTS_ENGINE: Optional[str] = None
    GPT_SOVITS_PRESET: Optional[str] = None
    GPT_SOVITS_MODEL_ROOT: Optional[str] = None

    GPT_SOVITS_TEXT_LANG: Optional[str] = None
    GPT_SOVITS_PROMPT_LANG: Optional[str] = None
    GPT_SOVITS_PROMPT_TEXT: Optional[str] = None
    GPT_SOVITS_REFERENCE_WAV_PATH: Optional[str] = None

    TOP_P: Optional[float] = None
    TEMPERATURE: Optional[float] = None
    REPETITION_PENALTY: Optional[float] = None
    SEED: Optional[int] = None
    SPEED: Optional[float] = None
    FORMAT: Optional[str] = None

    @field_validator("GPT_SOVITS_REFERENCE_WAV_PATH")
    @classmethod
    def _resolve_reference_wav_path(cls, v: Optional[str]) -> Optional[str]:
        if not v:
            return v
        return _resolve_path_from_server_root(v)

    @field_validator("TTS_CHECKPOINT_PATH", "GPT_SOVITS_MODEL_ROOT")
    @classmethod
    def _resolve_paths_from_server_root(
        cls, v: Optional[str]
    ) -> Optional[str]:
        if not v:
            return v
        return _resolve_path_from_server_root(v)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(Path(__file__).resolve().parents[2] / ".env"),
        extra="ignore",
        case_sensitive=False,
    )

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> Tuple[PydanticBaseSettingsSource, ...]:
        yaml_path = Path(__file__).resolve().parents[2] / "config.yaml"
        yaml_settings = YamlConfigSettingsSource(settings_cls, yaml_path)

        return (
            init_settings,
            env_settings,
            dotenv_settings,
            yaml_settings,
            file_secret_settings,
        )

    PROJECT_NAME: str = ""

    # Gemini API Key (환경변수에서 로드)
    GOOGLE_API_KEY: str = Field(
        default="",
        validation_alias=AliasChoices(
            "GMS_API_KEY",
            "gms_api_key",
        ),
    )

    stt_param: STTParams = Field(
        default_factory=STTParams,
        validation_alias=AliasChoices(
            "STT_PARAMS",
            "stt_params",
            "STT_PARAM",
            "stt_param",
        ),
    )

    llm_param: LLMParams = Field(
        default_factory=LLMParams,
        validation_alias=AliasChoices(
            "LLM_PARAMS",
            "llm_params",
            "LLM_PARAM",
            "llm_param",
        ),
    )

    tts_param: Optional[TTSParams] = Field(
        default=None,
        validation_alias=AliasChoices(
            "TTS_PARAMS",
            "tts_params",
            "TTS_PARAM",
            "tts_param",
        ),
    )

    @property
    def stt(self) -> STTParams:
        return self.stt_param

    @property
    def llm(self) -> LLMParams:
        return self.llm_param

    @property
    def tts(self) -> TTSParams:
        return self.tts_param if self.tts_param is not None else TTSParams()

    DEVICE: str = Field(
        default="cuda",
        validation_alias=AliasChoices(
            "DEVICE",
            "device",
        ),
    )

    CUDA_VISIBLE_DEVICES: str = Field(
        default="",
        validation_alias=AliasChoices(
            "CUDA_VISIBLE_DEVICES",
            "cuda_visible_devices",
        ),
    )


settings: Settings = Settings()
