"""
config.py — Centralised configuration using pydantic-settings.
Never hardcode secrets. Loads from .env.
"""
from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # LLM
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"

    # Telegram
    telegram_bot_token: str = ""
    owner_telegram_id: int = 0

    # Owner auth (FastAPI)
    owner_username: str = "owner"
    owner_password_hash: str = ""
    secret_key: str = "dev-only-change-me"
    access_token_expire_minutes: int = 60

    # Paths
    chroma_path: str = "data/chroma"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def chroma_dir(self) -> Path:
        p = Path(self.chroma_path)
        p.mkdir(parents=True, exist_ok=True)
        return p

    def llm_configured(self) -> bool:
        return bool(self.groq_api_key.strip())

    def telegram_configured(self) -> bool:
        return bool(self.telegram_bot_token.strip()) and self.owner_telegram_id > 0


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()