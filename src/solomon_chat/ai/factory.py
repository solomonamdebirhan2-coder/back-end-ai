from solomon_chat.ai.provider import AIProvider
from solomon_chat.ai.providers.mock import MockProvider
from solomon_chat.config.settings import get_settings


def get_ai_provider() -> AIProvider:
    settings = get_settings()
    provider = settings.ai_provider.strip().lower()

    if provider == "mock":
        return MockProvider()
    if provider == "anthropic":
        from solomon_chat.ai.providers.anthropic import AnthropicProvider
        return AnthropicProvider()
    if provider == "openai":
        from solomon_chat.ai.providers.openai import OpenAIProvider
        return OpenAIProvider()
    if provider == "gemini":
        from solomon_chat.ai.providers.gemini import GeminiProvider
        return GeminiProvider()

    raise RuntimeError(
        f"Unsupported AI_PROVIDER '{settings.ai_provider}'. "
        "Choose mock, anthropic, openai, or gemini."
    )
