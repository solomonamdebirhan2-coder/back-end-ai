from collections.abc import AsyncIterator

from anthropic import AsyncAnthropic

from solomon_chat.ai.provider import GenerationResult, StreamEvent
from solomon_chat.config.settings import get_settings


class AnthropicProvider:
    name = "anthropic"

    def __init__(self) -> None:
        settings = get_settings()
        if not settings.anthropic_api_key:
            raise RuntimeError("ANTHROPIC_API_KEY is not configured")
        self.model = settings.anthropic_model
        self.client = AsyncAnthropic(
            api_key=settings.anthropic_api_key,
            timeout=settings.provider_timeout_seconds,
            max_retries=0,
        )

    async def aclose(self) -> None:
        await self.client.close()

    async def generate(self, messages: list[dict[str, str]]) -> GenerationResult:
        system_messages = [m["content"] for m in messages if m["role"] == "system"]
        conversation = [m for m in messages if m["role"] != "system"]
        response = await self.client.messages.create(
            model=self.model,
            max_tokens=1200,
            system="\n".join(system_messages) or "You are Solomon Chat, a helpful assistant.",
            messages=conversation,
        )
        return GenerationResult(
            text="".join(block.text for block in response.content if block.type == "text"),
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
        )

    async def stream(self, messages: list[dict[str, str]]) -> AsyncIterator[StreamEvent]:
        system_messages = [m["content"] for m in messages if m["role"] == "system"]
        conversation = [m for m in messages if m["role"] != "system"]
        async with self.client.messages.stream(
            model=self.model,
            max_tokens=1200,
            system="\n".join(system_messages) or "You are Solomon Chat, a helpful assistant.",
            messages=conversation,
        ) as stream:
            async for text in stream.text_stream:
                yield StreamEvent(text=text)
            final_message = await stream.get_final_message()
            yield StreamEvent(
                input_tokens=final_message.usage.input_tokens,
                output_tokens=final_message.usage.output_tokens,
            )
