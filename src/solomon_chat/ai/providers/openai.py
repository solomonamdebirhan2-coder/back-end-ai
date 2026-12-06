from collections.abc import AsyncIterator

from openai import AsyncOpenAI

from solomon_chat.ai.provider import GenerationResult, StreamEvent
from solomon_chat.config.settings import get_settings


class OpenAIProvider:
    name = "openai"

    def __init__(self) -> None:
        settings = get_settings()
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is not configured")
        self.model = settings.openai_model
        self.client = AsyncOpenAI(
            api_key=settings.openai_api_key,
            timeout=settings.provider_timeout_seconds,
            max_retries=0,
        )

    async def aclose(self) -> None:
        await self.client.close()

    @staticmethod
    def _messages(messages: list[dict[str, str]]) -> list[dict[str, str]]:
        return [
            {"role": message["role"], "content": message["content"]}
            for message in messages
            if message["role"] in {"system", "user", "assistant"}
        ]

    async def generate(self, messages: list[dict[str, str]]) -> GenerationResult:
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=self._messages(messages),
            max_completion_tokens=1200,
        )
        usage = response.usage
        return GenerationResult(
            text=response.choices[0].message.content or "",
            input_tokens=usage.prompt_tokens if usage else None,
            output_tokens=usage.completion_tokens if usage else None,
        )

    async def stream(self, messages: list[dict[str, str]]) -> AsyncIterator[StreamEvent]:
        stream = await self.client.chat.completions.create(
            model=self.model,
            messages=self._messages(messages),
            max_completion_tokens=1200,
            stream=True,
            stream_options={"include_usage": True},
        )
        async for chunk in stream:
            if chunk.choices:
                text = chunk.choices[0].delta.content
                if text:
                    yield StreamEvent(text=text)
            if chunk.usage:
                yield StreamEvent(
                    input_tokens=chunk.usage.prompt_tokens,
                    output_tokens=chunk.usage.completion_tokens,
                )
