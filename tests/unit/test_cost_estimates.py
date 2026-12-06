from decimal import Decimal

import pytest
from pydantic import ValidationError

from solomon_chat.api.v1.messages import estimate_cost_usd
from solomon_chat.config.settings import Settings


def test_cost_estimate_uses_configured_per_million_rates():
    settings = Settings(
        input_cost_per_million_usd=Decimal("3"),
        output_cost_per_million_usd=Decimal("15"),
    )

    cost = estimate_cost_usd(1000, 2000, settings)

    assert cost == Decimal("0.033")


def test_cost_estimate_is_unavailable_without_provider_token_counts():
    settings = Settings()

    assert estimate_cost_usd(None, 2000, settings) is None
    assert estimate_cost_usd(1000, None, settings) is None


def test_cost_estimate_is_unavailable_without_configured_prices():
    settings = Settings()

    assert estimate_cost_usd(1000, 2000, settings) is None


def test_input_and_output_prices_must_be_configured_together():
    with pytest.raises(ValidationError):
        Settings(input_cost_per_million_usd=Decimal("2"))


def test_token_prices_cannot_be_negative():
    with pytest.raises(ValidationError):
        Settings(
            input_cost_per_million_usd=Decimal("-1"),
            output_cost_per_million_usd=Decimal("2"),
        )


def test_daily_cost_limit_requires_both_token_prices():
    with pytest.raises(ValidationError):
        Settings(max_daily_estimated_cost_usd=Decimal("5"))


def test_production_requires_explicit_allowed_hosts():
    with pytest.raises(ValidationError):
        Settings(
            environment="production",
            jwt_secret_key="unique-secret-for-production-tests-123456",
        )
