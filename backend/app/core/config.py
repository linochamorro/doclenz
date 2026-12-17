from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

_PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        env_prefix="DOCLENZ_",
        extra="ignore",
    )

    db_backend: Literal["sqlite", "postgres"] = "sqlite"
    db_url: str = "sqlite:///data/doclenz.db"
    host: str = "127.0.0.1"
    port: int = 8000
    api_prefix: str = "/api/v1"
    storage_path: str = "data/documents"
    storage_quota_mb: int = Field(default=2048, ge=512)
    log_level: str = "INFO"
    auth_secret: SecretStr | None = None
    cors_allowed_origins: Annotated[tuple[str, ...], NoDecode] = (
        "http://127.0.0.1:5173",
        "http://localhost:5173",
        "http://127.0.0.1:8000",
        "http://localhost:8000",
    )
    frontend_dist: str | None = None
    app_root: str | None = None
    managed_restart: bool = False
    llm_enabled: bool = Field(default=False, validation_alias="LLM_ENABLED")
    llm_provider: Literal["disabled", "gemini", "openai", "deepseek"] = Field(
        default="disabled",
        validation_alias="LLM_PROVIDER",
    )
    fastembed_cache_path: str | None = Field(
        default=None,
        validation_alias="FASTEMBED_CACHE_PATH",
    )
    disable_native_picker: bool = False

    @field_validator("cors_allowed_origins", mode="before")
    @classmethod
    def _parse_cors_origins(cls, value: object) -> object:
        if isinstance(value, str):
            raw = value.strip()
            if not raw:
                return ()
            if raw.startswith("["):
                parsed = json.loads(raw)
                if isinstance(parsed, list):
                    return tuple(str(item).strip() for item in parsed if str(item).strip())
                raise ValueError(
                    "cors_allowed_origins debe ser una lista o textos separados por coma"
                )
            return tuple(part.strip() for part in raw.split(",") if part.strip())
        return value


settings = Settings()
