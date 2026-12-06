import asyncio

import pytest

from solomon_chat.application.services.chat import (
    AIProviderTimeoutError,
    ChatService,
)


class SlowProvider:
    name = "slow"
    model = "test-model"

    async def generate(self, messages):
        await asyncio.sleep(0.1)
        return "too late"

    async def stream(self, messages):
        yield "first"
        await asyncio.sleep(0.1)
        yield "second"


def test_generate_raises_clear_timeout_error():
    async def run():
        service = ChatService(SlowProvider(), timeout_seconds=0.01)
        with pytest.raises(AIProviderTimeoutError):
            await service.reply([{"role": "user", "content": "hello"}])

    asyncio.run(run())


def test_stream_raises_timeout_after_stream_starts():
    async def run():
        service = ChatService(SlowProvider(), timeout_seconds=0.01)
        chunks = []

        with pytest.raises(AIProviderTimeoutError):
            async for chunk in service.stream_reply(
                [{"role": "user", "content": "hello"}]
            ):
                chunks.append(chunk)

        assert chunks == ["first"]

    asyncio.run(run())


def test_generate_returns_before_deadline():
    class FastProvider(SlowProvider):
        async def generate(self, messages):
            return "quick answer"

    async def run():
        service = ChatService(FastProvider(), timeout_seconds=1)
        result = await service.reply([{"role": "user", "content": "hello"}])
        assert result == "quick answer"

    asyncio.run(run())
