from collections.abc import AsyncIterator
from typing import Protocol


class AIProvider(Protocol):
    name: str
    model: str

    async def generate(self, messages: list[dict[str, str]]) -> str: ...

    async def stream(self, messages: list[dict[str, str]]) -> AsyncIterator[str]: ...
