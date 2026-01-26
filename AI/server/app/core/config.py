from pathlib import Path
from typing import Any, Dict, Tuple

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic_settings.sources import PydanticBaseSettingsSource

try:
    import yaml  # type: ignore
except Exception:  # pragma: no cover
    yaml = None


class YamlConfigSettingsSource:
    def __init__(self, yaml_path: Path):
        self.yaml_path = yaml_path

    def __call__(self) -> Dict[str, Any]:
        if yaml is None:
            return {}
        if not self.yaml_path.exists():
            return {}

        data = yaml.safe_load(self.yaml_path.read_text(encoding="utf-8"))
        if data is None or not isinstance(data, dict):
            return {}

        normalized: Dict[str, Any] = {}
        for k, v in data.items():
            if isinstance(k, str):
                normalized[k.upper()] = v
            else:
                normalized[k] = v
        return normalized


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

    PROJECT_NAME: str = "Kids AI Chatbot Server"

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
