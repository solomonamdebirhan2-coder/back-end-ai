from decimal import Decimal
from functools import lru_cache

from pydantic import Field, model_validator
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
    anthropic_model: str = "claude-sonnet-5"
    openai_api_key: str | None = None
    openai_model: str = "gpt-6.2-sol"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.8-flash"
    google_client_id: str | None = None
    google_client_secret: str | None = None
    microsoft_client_id: str | None = None
    microsoft_client_secret: str | None = None
    microsoft_tenant: str = "common"
    frontend_url: str = "http://localhost:3000"
    public_api_url: str = "http://localhost:8000"
    max_message_chars: int = 4000
    max_messages_per_conversation: int = 200
    max_requests_per_minute: int = 10
    max_daily_requests: int = 200
    max_daily_input_chars: int = 200000
    provider_timeout_seconds: int = Field(default=45, ge=1, le=300)
    input_cost_per_million_usd: Decimal | None = Field(default=None, ge=0)
    output_cost_per_million_usd: Decimal | None = Field(default=None, ge=0)
    max_daily_estimated_cost_usd: Decimal | None = Field(default=None, gt=0)
    max_login_attempts_per_email: int = Field(default=5, ge=1, le=50)
    max_login_attempts_per_ip: int = Field(default=20, ge=1, le=200)
    login_rate_window_minutes: int = Field(default=15, ge=1, le=1440)
    allowed_hosts: list[str] = Field(
        default_factory=lambda: ["localhost", "127.0.0.1", "testserver"]
    )
    cors_allowed_origins: list[str] = Field(default_factory=list)
    # Shared secret that lets a trusted front-end proxy tell us the real browser IP.
    # Unset (default) = never trust forwarded IP headers.
    trusted_proxy_secret: str | None = Field(default=None, min_length=32)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_production_secrets(self):
        if self.environment.strip().lower() == "production":
            if self.database_url.strip().lower().startswith("sqlite"):
                raise ValueError("Production requires PostgreSQL or another server database")
            if not self.allowed_hosts or "*" in self.allowed_hosts:
                raise ValueError("Configure explicit ALLOWED_HOSTS for production")
            if set(self.allowed_hosts) == {"localhost", "127.0.0.1", "testserver"}:
                raise ValueError("Replace development ALLOWED_HOSTS before production")
            if "*" in self.cors_allowed_origins:
                raise ValueError("Wildcard CORS origins are not allowed in production")
            if self.jwt_secret_key in {
                "local-development-secret-change-before-deployment-2026",
                EXAMPLE_SECRET,
            }:
                raise ValueError("Set a unique JWT_SECRET_KEY before production deployment")
            if len(self.jwt_secret_key) < 32:
                raise ValueError("JWT_SECRET_KEY must be at least 32 characters")
        if (self.input_cost_per_million_usd is None) != (
            self.output_cost_per_million_usd is None
        ):
            raise ValueError("Configure both input and output token prices, or leave both unset")
        if self.max_daily_estimated_cost_usd is not None and (
            self.input_cost_per_million_usd is None
            or self.output_cost_per_million_usd is None
        ):
            raise ValueError("A daily estimated-cost limit requires both token prices")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
