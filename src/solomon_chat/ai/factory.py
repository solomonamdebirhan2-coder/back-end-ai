from threading import RLock

from solomon_chat.ai.provider import AIProvider
from solomon_chat.ai.providers.mock import MockProvider
from solomon_chat.config.settings import get_settings

_provider_cache: dict[tuple[str, str | None, str, int], AIProvider] = {}
_provider_cache_lock = RLock()


def get_ai_provider() -> AIProvider:
    settings = get_settings()
    provider = settings.ai_provider.strip().lower()

    if provider == "mock":
        api_key, model = None, "mock"
    elif provider == "anthropic":
        api_key, model = settings.anthropic_api_key, settings.anthropic_model
    elif provider == "openai":
        api_key, model = settings.openai_api_key, settings.openai_model
    elif provider == "gemini":
        api_key, model = settings.gemini_api_key, settings.gemini_model
    else:
        raise RuntimeError(
            f"Unsupported AI_PROVIDER '{settings.ai_provider}'. "
            "Choose mock, anthropic, openai, or gemini."
        )

    cache_key = (provider, api_key, model, settings.provider_timeout_seconds)
    with _provider_cache_lock:
        cached = _provider_cache.get(cache_key)
        if cached is not None:
            return cached

        if provider == "mock":
            instance = MockProvider()
        elif provider == "anthropic":
            from solomon_chat.ai.providers.anthropic import AnthropicProvider
            instance = AnthropicProvider()
        elif provider == "openai":
            from solomon_chat.ai.providers.openai import OpenAIProvider
            instance = OpenAIProvider()
        else:
            from solomon_chat.ai.providers.gemini import GeminiProvider
            instance = GeminiProvider()

        _provider_cache[cache_key] = instance
        return instance


def clear_provider_cache() -> list[AIProvider]:
    """Remove cached providers and return them for application shutdown."""
    with _provider_cache_lock:
        providers = list(_provider_cache.values())
        _provider_cache.clear()
    return providers


async def close_ai_providers() -> None:
    """Close cached SDK clients when the application shuts down."""
    for provider in clear_provider_cache():
        close = getattr(provider, "aclose", None)
        if close is not None:
            await close()
