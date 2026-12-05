from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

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
    cors_allowed_origins: tuple[str, ...] = (
        "http://127.0.0.1:5173",
        "http://localhost:5173",
    )
    llm_enabled: bool = Field(default=False, validation_alias="LLM_ENABLED")
    llm_provider: Literal["disabled", "gemini", "openai", "deepseek"] = Field(
        default="disabled",
        validation_alias="LLM_PROVIDER",
    )
    disable_native_picker: bool = False


settings = Settings()
