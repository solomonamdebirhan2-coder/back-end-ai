from collections.abc import AsyncIterator

from google import genai
from google.genai import types

from solomon_chat.ai.provider import GenerationResult, StreamEvent
from solomon_chat.config.settings import get_settings


class GeminiProvider:
    name = "gemini"

    def __init__(self) -> None:
        settings = get_settings()
        if not settings.gemini_api_key:
            raise RuntimeError("GEMINI_API_KEY is not configured")
        self.model = settings.gemini_model
        self.client = genai.Client(
            api_key=settings.gemini_api_key,
            http_options=types.HttpOptions(
                timeout=settings.provider_timeout_seconds * 1000,
                retry_options=types.HttpRetryOptions(attempts=3),
            ),
        )

    async def aclose(self) -> None:
        self.client.close()

    @staticmethod
    def _contents(messages: list[dict[str, str]]) -> tuple[str | None, list[types.Content]]:
        system_messages = [
            item["content"] for item in messages if item["role"] == "system"
        ]
        contents = [
            types.Content(
                role="model" if item["role"] == "assistant" else "user",
                parts=[types.Part.from_text(text=item["content"])],
            )
            for item in messages
            if item["role"] in {"user", "assistant"}
        ]
        system_instruction = "\n".join(system_messages) or None
        return system_instruction, contents

    async def generate(self, messages: list[dict[str, str]]) -> GenerationResult:
        system_instruction, contents = self._contents(messages)
        response = await self.client.aio.models.generate_content(
            model=self.model,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                max_output_tokens=1200,
            ),
        )
        usage = response.usage_metadata
        return GenerationResult(
            text=response.text or "",
            input_tokens=usage.prompt_token_count if usage else None,
            output_tokens=usage.candidates_token_count if usage else None,
        )

    async def stream(self, messages: list[dict[str, str]]) -> AsyncIterator[StreamEvent]:
        system_instruction, contents = self._contents(messages)
        stream = await self.client.aio.models.generate_content_stream(
            model=self.model,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                max_output_tokens=1200,
            ),
        )
        async for chunk in stream:
            if chunk.text:
                yield StreamEvent(text=chunk.text)
            usage = chunk.usage_metadata
            if usage:
                yield StreamEvent(
                    input_tokens=usage.prompt_token_count,
                    output_tokens=usage.candidates_token_count,
                )
