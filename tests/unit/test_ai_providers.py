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


def test_anthropic_generation_captures_provider_token_usage():
    import asyncio
    from types import SimpleNamespace

    from solomon_chat.ai.providers.anthropic import AnthropicProvider

    async def run():
        provider = object.__new__(AnthropicProvider)
        provider.model = "test-model"

        async def create(**kwargs):
            return SimpleNamespace(
                content=[SimpleNamespace(type="text", text="hello")],
                usage=SimpleNamespace(input_tokens=11, output_tokens=7),
            )

        provider.client = SimpleNamespace(
            messages=SimpleNamespace(create=create)
        )
        result = await provider.generate([{"role": "user", "content": "hi"}])
        assert result.text == "hello"
        assert result.input_tokens == 11
        assert result.output_tokens == 7

    asyncio.run(run())


def test_openai_generation_captures_provider_token_usage():
    import asyncio
    from types import SimpleNamespace

    from solomon_chat.ai.providers.openai import OpenAIProvider

    async def run():
        provider = object.__new__(OpenAIProvider)
        provider.model = "test-model"

        async def create(**kwargs):
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(content="hello")
                    )
                ],
                usage=SimpleNamespace(prompt_tokens=12, completion_tokens=8),
            )

        provider.client = SimpleNamespace(
            chat=SimpleNamespace(
                completions=SimpleNamespace(create=create)
            )
        )
        result = await provider.generate([{"role": "user", "content": "hi"}])
        assert result.text == "hello"
        assert result.input_tokens == 12
        assert result.output_tokens == 8

    asyncio.run(run())


def test_gemini_generation_captures_provider_token_usage():
    import asyncio
    from types import SimpleNamespace

    from solomon_chat.ai.providers.gemini import GeminiProvider

    async def run():
        provider = object.__new__(GeminiProvider)
        provider.model = "test-model"

        async def generate_content(**kwargs):
            return SimpleNamespace(
                text="hello",
                usage_metadata=SimpleNamespace(
                    prompt_token_count=13,
                    candidates_token_count=9,
                ),
            )

        provider.client = SimpleNamespace(
            aio=SimpleNamespace(
                models=SimpleNamespace(generate_content=generate_content)
            )
        )
        result = await provider.generate([{"role": "user", "content": "hi"}])
        assert result.text == "hello"
        assert result.input_tokens == 13
        assert result.output_tokens == 9

    asyncio.run(run())
