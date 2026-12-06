from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class GenerationResult:
    text: str
    input_tokens: int | None = None
    output_tokens: int | None = None


@dataclass(frozen=True)
class StreamEvent:
    text: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None


class AIProvider(Protocol):
    name: str
    model: str

    async def generate(self, messages: list[dict[str, str]]) -> GenerationResult: ...

    async def stream(self, messages: list[dict[str, str]]) -> AsyncIterator[StreamEvent]: ...
