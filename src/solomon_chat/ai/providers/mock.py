from collections.abc import AsyncIterator

from solomon_chat.ai.provider import GenerationResult, StreamEvent


class MockProvider:
    name = "mock"
    model = "local-demo"

    async def generate(self, messages: list[dict[str, str]]) -> GenerationResult:
        latest = messages[-1]["content"] if messages else ""
        return GenerationResult(
            text=f"Solomon Chat is running in demo mode. You said: {latest}"
        )

    async def stream(self, messages: list[dict[str, str]]) -> AsyncIterator[StreamEvent]:
        answer = (await self.generate(messages)).text
        for word in answer.split(" "):
            yield StreamEvent(text=word + " ")
