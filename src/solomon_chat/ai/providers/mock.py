from collections.abc import AsyncIterator


class MockProvider:
    name = "mock"
    model = "local-demo"

    async def generate(self, messages: list[dict[str, str]]) -> str:
        latest = messages[-1]["content"] if messages else ""
        return f"Solomon Chat is running in demo mode. You said: {latest}"

    async def stream(self, messages: list[dict[str, str]]) -> AsyncIterator[str]:
        answer = await self.generate(messages)
        for word in answer.split(" "):
            yield word + " "
