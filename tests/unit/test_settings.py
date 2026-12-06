import pytest
from pydantic import ValidationError

from solomon_chat.config.settings import EXAMPLE_SECRET, Settings


def test_production_rejects_example_secret():
    with pytest.raises(ValidationError):
        Settings(
            environment="production",
            jwt_secret_key=EXAMPLE_SECRET,
            allowed_hosts=["api.example.com"],
        )


def test_production_accepts_a_unique_long_secret():
    settings = Settings(
        environment="production",
        jwt_secret_key="a-unique-production-secret-with-more-than-32-characters",
        allowed_hosts=["api.example.com"],
    )
    assert settings.environment == "production"


def test_production_rejects_wildcard_allowed_hosts():
    with pytest.raises(ValidationError):
        Settings(
            environment="production",
            jwt_secret_key="a-unique-production-secret-with-more-than-32-characters",
            allowed_hosts=["*"],
        )
