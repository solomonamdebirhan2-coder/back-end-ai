import importlib

import pytest

from solomon_chat.ai import factory
from solomon_chat.ai.providers.mock import MockProvider
from solomon_chat.config.settings import Settings


@pytest.fixture(autouse=True)
def reset_provider_cache():
    factory.clear_provider_cache()
    yield
    factory.clear_provider_cache()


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
    provider_module = importlib.import_module(f"solomon_chat.ai.providers.{provider}")
    monkeypatch.setattr(provider_module, "get_settings", lambda: Settings(ai_provider=provider, anthropic_api_key=None, openai_api_key=None, gemini_api_key=None))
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


def test_anthropic_client_uses_application_timeout_without_sdk_retries(monkeypatch):
    from types import SimpleNamespace

    from solomon_chat.ai.providers import anthropic as module

    captured = {}

    class FakeClient:
        def __init__(self, **kwargs):
            captured.update(kwargs)

    monkeypatch.setattr(
        module, "get_settings",
        lambda: Settings(
            anthropic_api_key="test-key",
            provider_timeout_seconds=17,
        ),
    )
    monkeypatch.setattr(module, "AsyncAnthropic", FakeClient)

    provider = module.AnthropicProvider()

    assert provider.model == "claude-sonnet-5"
    assert captured["timeout"] == 17
    assert captured["max_retries"] == 0


def test_openai_client_uses_application_timeout_without_sdk_retries(monkeypatch):
    from solomon_chat.ai.providers import openai as module

    captured = {}

    class FakeClient:
        def __init__(self, **kwargs):
            captured.update(kwargs)

    monkeypatch.setattr(
        module, "get_settings",
        lambda: Settings(
            openai_api_key="test-key",
            provider_timeout_seconds=19,
        ),
    )
    monkeypatch.setattr(module, "AsyncOpenAI", FakeClient)

    provider = module.OpenAIProvider()

    assert provider.model == "gpt-6.2-sol"
    assert captured["timeout"] == 19
    assert captured["max_retries"] == 0


def test_gemini_client_uses_application_timeout_and_retries_transient_errors(monkeypatch):
    from solomon_chat.ai.providers import gemini as module

    captured = {}

    class FakeClient:
        def __init__(self, **kwargs):
            captured.update(kwargs)

    monkeypatch.setattr(
        module, "get_settings",
        lambda: Settings(
            gemini_api_key="test-key",
            provider_timeout_seconds=23,
        ),
    )
    monkeypatch.setattr(module.genai, "Client", FakeClient)

    provider = module.GeminiProvider()

    assert provider.model == "gemini-3.8-flash"
    assert captured["http_options"].timeout == 23000
    assert captured["http_options"].retry_options.attempts == 3

@pytest.mark.parametrize(
    ("provider", "module_name", "class_name"),
    [
        ("anthropic", "anthropic", "AnthropicProvider"),
        ("openai", "openai", "OpenAIProvider"),
        ("gemini", "gemini", "GeminiProvider"),
    ],
)
def test_factory_selects_configured_provider_without_live_api_call(
    monkeypatch, provider, module_name, class_name
):
    import importlib

    settings = Settings(ai_provider=provider)
    monkeypatch.setattr(factory, "get_settings", lambda: settings)

    provider_module = importlib.import_module(
        f"solomon_chat.ai.providers.{module_name}"
    )
    sentinel = object()
    monkeypatch.setattr(provider_module, class_name, lambda: sentinel)

    assert factory.get_ai_provider() is sentinel


def test_factory_normalizes_provider_name_whitespace(monkeypatch):
    monkeypatch.setattr(
        factory, "get_settings", lambda: Settings(ai_provider=" mock ")
    )
    assert isinstance(factory.get_ai_provider(), MockProvider)


@pytest.mark.parametrize(
    ("provider", "module_name", "class_name"),
    [
        ("anthropic", "anthropic", "AnthropicProvider"),
        ("openai", "openai", "OpenAIProvider"),
        ("gemini", "gemini", "GeminiProvider"),
    ],
)
def test_factory_reuses_provider_for_unchanged_configuration(
    monkeypatch, provider, module_name, class_name
):
    from types import SimpleNamespace

    settings = Settings(
        ai_provider=provider,
        anthropic_api_key="anthropic-test-key",
        openai_api_key="openai-test-key",
        gemini_api_key="gemini-test-key",
    )
    monkeypatch.setattr(factory, "get_settings", lambda: settings)
    provider_module = importlib.import_module(
        f"solomon_chat.ai.providers.{module_name}"
    )
    instances = []

    def build_provider():
        instance = SimpleNamespace()
        instances.append(instance)
        return instance

    monkeypatch.setattr(provider_module, class_name, build_provider)

    first = factory.get_ai_provider()
    second = factory.get_ai_provider()

    assert first is second
    assert len(instances) == 1


def test_factory_does_not_reuse_provider_after_model_configuration_changes(monkeypatch):
    from types import SimpleNamespace

    settings = Settings(
        ai_provider="openai",
        openai_api_key="openai-test-key",
        openai_model="model-one",
    )
    monkeypatch.setattr(factory, "get_settings", lambda: settings)
    module = importlib.import_module("solomon_chat.ai.providers.openai")
    instances = []

    def build_provider():
        instance = SimpleNamespace()
        instances.append(instance)
        return instance

    monkeypatch.setattr(module, "OpenAIProvider", build_provider)
    first = factory.get_ai_provider()
    settings.openai_model = "model-two"
    second = factory.get_ai_provider()

    assert first is not second
    assert len(instances) == 2


def test_factory_closes_cached_provider_clients():
    import asyncio
    from types import SimpleNamespace

    closed = []

    async def close_client():
        closed.append(True)

    factory._provider_cache[("test", None, "test", 1)] = SimpleNamespace(
        aclose=close_client
    )

    asyncio.run(factory.close_ai_providers())

    assert closed == [True]
    assert factory._provider_cache == {}
