from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Realtime Voice FastAPI"
    environment: str = "local"
    debug: bool = True

    jwt_secret_key: str = Field(default="change-me", min_length=16)
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60

    database_url: str = "sqlite:///./realtime_voice.db"
    allowed_origins: str = "http://127.0.0.1:8000,http://localhost:8000"

    openai_api_key: str = ""
    openai_realtime_model: str = "gpt-realtime"
    openai_realtime_voice: str = "marin"
    openai_transcription_model: str = "gpt-4o-transcribe"
    openai_realtime_instructions: str = (
        "You are a concise, helpful realtime voice assistant. Answer clearly and briefly."
    )
    openai_client_secret_ttl_seconds: int = 60

    voice_session_rate_limit: int = 10
    voice_session_rate_window_seconds: int = 3600
    transcript_write_rate_limit: int = 120
    transcript_write_rate_window_seconds: int = 3600

    @field_validator("debug", mode="before")
    @classmethod
    def parse_debug(cls, value):
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {"release", "prod", "production"}:
                return False
            if normalized in {"dev", "development"}:
                return True
        return value

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    @property
    def cors_allowed_origins(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.allowed_origins.split(",")
            if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
