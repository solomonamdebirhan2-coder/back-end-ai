import pytest
from pydantic import ValidationError

from solomon_chat.config.settings import EXAMPLE_SECRET, Settings


def test_production_rejects_example_secret():
    with pytest.raises(ValidationError):
        Settings(environment="production", jwt_secret_key=EXAMPLE_SECRET)


def test_production_accepts_a_unique_long_secret():
    settings = Settings(
        environment="production",
        jwt_secret_key="a-unique-production-secret-with-more-than-32-characters",
    )
    assert settings.environment == "production"
