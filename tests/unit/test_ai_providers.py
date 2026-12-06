import pytest

from solomon_chat.ai import factory
from solomon_chat.ai.providers.mock import MockProvider
from solomon_chat.config.settings import Settings


def test_factory_returns_mock_provider(monkeypatch):
    monkeypatch.setattr(
        factory, "get_settings", lambda: Settings(ai_provider="mock")
    )
    assert isinstance(factory.get_ai_provider(), MockProvider)


@pytest.mark.parametrize(
    ("provider", "expected_error"),
    [
        ("anthropic", "ANTHROPIC_API_KEY is not configured"),
        ("openai", "OPENAI_API_KEY is not configured"),
        ("gemini", "GEMINI_API_KEY is not configured"),
    ],
)
def test_real_provider_requires_its_own_api_key(
    monkeypatch, provider, expected_error
):
    monkeypatch.setattr(
        factory, "get_settings", lambda: Settings(ai_provider=provider)
    )
    with pytest.raises(RuntimeError, match=expected_error):
        factory.get_ai_provider()


def test_factory_rejects_unknown_provider(monkeypatch):
    monkeypatch.setattr(
        factory, "get_settings", lambda: Settings(ai_provider="unknown")
    )
    with pytest.raises(RuntimeError, match="Unsupported AI_PROVIDER"):
        factory.get_ai_provider()
