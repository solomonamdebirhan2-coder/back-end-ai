from collections.abc import AsyncIterator

from solomon_chat.ai.provider import AIProvider


class ChatService:
    """Coordinates chat generation without depending on a vendor SDK."""

    def __init__(self, provider: AIProvider):
        self.provider = provider

    async def reply(self, messages: list[dict[str, str]]) -> str:
        return await self.provider.generate(messages)

    async def stream_reply(self, messages: list[dict[str, str]]) -> AsyncIterator[str]:
        async for chunk in self.provider.stream(messages):
            yield chunk
