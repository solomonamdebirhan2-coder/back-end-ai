import pytest
from pydantic import ValidationError

from solomon_chat.config.settings import EXAMPLE_SECRET, Settings


def test_production_rejects_example_secret():
    with pytest.raises(ValidationError):
        Settings(
            environment="production",
            jwt_secret_key=EXAMPLE_SECRET,
            allowed_hosts=["api.example.com"],
            database_url="postgresql://user:password@localhost/db",
        )


def test_production_accepts_a_unique_long_secret():
    settings = Settings(
        environment="production",
        database_url="postgresql://user:password@localhost/db",
        jwt_secret_key="a-unique-production-secret-with-more-than-32-characters",
        allowed_hosts=["api.example.com"],
    )
    assert settings.environment == "production"


def test_production_rejects_wildcard_allowed_hosts():
    with pytest.raises(ValidationError):
        Settings(
            environment="production",
            database_url="postgresql://user:password@localhost/db",
            jwt_secret_key="a-unique-production-secret-with-more-than-32-characters",
            allowed_hosts=["*"],
        )


def test_production_rejects_sqlite_database():
    with pytest.raises(ValidationError, match="Production requires PostgreSQL"):
        Settings(
            environment="production",
            database_url="sqlite:///./solomon_chat.db",
            jwt_secret_key="a-unique-production-secret-with-more-than-32-characters",
            allowed_hosts=["api.example.com"],
        )
