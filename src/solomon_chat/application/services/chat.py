import asyncio
from collections.abc import AsyncIterator

from solomon_chat.ai.provider import AIProvider, GenerationResult, StreamEvent


class AIProviderTimeoutError(TimeoutError):
    """Raised when an AI provider exceeds the configured response deadline."""


class ChatService:
    """Coordinates chat generation without depending on a vendor SDK."""

    def __init__(self, provider: AIProvider, timeout_seconds: int = 45):
        self.provider = provider
        self.timeout_seconds = timeout_seconds

    async def reply(self, messages: list[dict[str, str]]) -> GenerationResult:
        try:
            async with asyncio.timeout(self.timeout_seconds):
                return await self.provider.generate(messages)
        except TimeoutError as exc:
            raise AIProviderTimeoutError from exc

    async def stream_reply(self, messages: list[dict[str, str]]) -> AsyncIterator[StreamEvent]:
        try:
            async with asyncio.timeout(self.timeout_seconds):
                async for event in self.provider.stream(messages):
                    yield event
        except TimeoutError as exc:
            raise AIProviderTimeoutError from exc
