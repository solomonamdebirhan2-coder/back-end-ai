from solomon_chat.ai.provider import AIProvider
from solomon_chat.ai.providers.mock import MockProvider
from solomon_chat.config.settings import get_settings


def get_ai_provider() -> AIProvider:
    provider = get_settings().ai_provider.lower()
    if provider == "mock":
        return MockProvider()
    if provider == "anthropic":
        from solomon_chat.ai.providers.anthropic import AnthropicProvider
        return AnthropicProvider()
    raise RuntimeError(f"Unsupported AI provider: {provider}")
