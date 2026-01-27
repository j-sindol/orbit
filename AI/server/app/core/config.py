from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from pydantic import (
    AliasChoices,
    BaseModel,
    Field,
    field_validator,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic_settings.sources import PydanticBaseSettingsSource

try:
    import yaml  # type: ignore
except Exception:  # pragma: no cover
    yaml = None


class YamlConfigSettingsSource:
    def __init__(self, yaml_path: Path):
        self.yaml_path = yaml_path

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

    def __call__(self) -> Dict[str, Any]:
        if yaml is None:
            return {}
        if not self.yaml_path.exists():
            return {}

        data = yaml.safe_load(self.yaml_path.read_text(encoding="utf-8"))
        if data is None or not isinstance(data, dict):
            return {}

        normalized = self._normalize(data)
        if isinstance(normalized, dict):
            return normalized
        return {}


class STTParams(BaseModel):
    WHISPER_MODEL_PATH: str = ""
    COMPUTE_TYPE: str = "float16"

    @field_validator("WHISPER_MODEL_PATH")
    @classmethod
    def _resolve_paths_from_server_root(cls, v: str) -> str:
        if not v:
            return v

        p = Path(v)
        if p.is_absolute():
            return str(p)

        server_root = Path(__file__).resolve().parents[2]
        return str((server_root / p).resolve())


class LLMParams(BaseModel):
    LLM_MODEL_NAME: str = ""
    BASE_URL: str = ""
    SYSTEM_INSTRUCTION: str = ""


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
        yaml_settings = YamlConfigSettingsSource(yaml_path)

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

    # Local Model Paths
    WHISPER_MODEL_PATH: str = ""
    TTS_CHECKPOINT_PATH: str = ""
    COMPUTE_TYPE: str = ""

    # LLM Params (config.yaml)
    LLM_MODEL_NAME: str = ""
    BASE_URL: str = ""
    LLM_SYSTEM_INSTRUCTION: str = Field(
        default="",
        validation_alias=AliasChoices(
            "LLM_SYSTEM_INSTRUCTION",
            "llm_system_instruction",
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

    @model_validator(mode="after")
    def _apply_nested_fallbacks(self):
        if (not self.WHISPER_MODEL_PATH) and getattr(
            getattr(self, "stt_param", None), "WHISPER_MODEL_PATH", ""
        ):
            self.WHISPER_MODEL_PATH = self.stt_param.WHISPER_MODEL_PATH

        if (not self.LLM_MODEL_NAME) and getattr(
            getattr(self, "llm_param", None), "LLM_MODEL_NAME", ""
        ):
            self.LLM_MODEL_NAME = self.llm_param.LLM_MODEL_NAME

        if (not self.BASE_URL) and getattr(
            getattr(self, "llm_param", None), "BASE_URL", ""
        ):
            self.BASE_URL = self.llm_param.BASE_URL

        if (not self.LLM_SYSTEM_INSTRUCTION) and getattr(
            getattr(self, "llm_param", None), "SYSTEM_INSTRUCTION", ""
        ):
            self.LLM_SYSTEM_INSTRUCTION = self.llm_param.SYSTEM_INSTRUCTION

        return self

    @field_validator("WHISPER_MODEL_PATH", "TTS_CHECKPOINT_PATH")
    @classmethod
    def _resolve_paths_from_server_root(cls, v: str) -> str:
        if not v:
            return v

        p = Path(v)
        if p.is_absolute():
            return str(p)

        server_root = Path(__file__).resolve().parents[2]
        return str((server_root / p).resolve())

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


settings = Settings()
