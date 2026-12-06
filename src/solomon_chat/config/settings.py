from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

EXAMPLE_SECRET = "replace-with-a-long-random-secret-before-deployment"


class Settings(BaseSettings):
    app_name: str = "Solomon Chat"
    environment: str = "development"
    database_url: str = "sqlite:///./solomon_chat.db"
    jwt_secret_key: str = "local-development-secret-change-before-deployment-2026"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30
    ai_provider: str = "mock"
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-3-5-haiku-latest"
    openai_api_key: str | None = None
    openai_model: str = "gpt-5.5"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.8-flash"
    max_message_chars: int = 4000
    max_messages_per_conversation: int = 200

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_production_secrets(self):
        if self.environment.lower() == "production":
            if self.jwt_secret_key in {
                "local-development-secret-change-before-deployment-2026",
                EXAMPLE_SECRET,
            }:
                raise ValueError("Set a unique JWT_SECRET_KEY before production deployment")
            if len(self.jwt_secret_key) < 32:
                raise ValueError("JWT_SECRET_KEY must be at least 32 characters")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
