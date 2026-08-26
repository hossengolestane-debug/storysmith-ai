"""Provider abstraction. Ollama is the only required Phase 1 provider."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, AsyncIterator


@dataclass
class GenerationChunk:
    text: str
    done: bool = False
    error: str | None = None
    model: str | None = None


@dataclass
class GenerateRequest:
    prompt: str
    system: str | None = None
    model: str | None = None
    temperature: float = 0.7
    max_tokens: int | None = None
    stop: list[str] = field(default_factory=list)
    json_mode: bool = False


class LLMProvider(ABC):
    name: str = "base"

    @abstractmethod
    async def health(self) -> dict[str, Any]:
        ...

    @abstractmethod
    async def list_models(self) -> list[dict[str, Any]]:
        ...

    @abstractmethod
    async def generate(self, request: GenerateRequest, cancel_event) -> AsyncIterator[GenerationChunk]:
        ...

    @abstractmethod
    async def embed(self, texts: list[str], model: str | None = None) -> list[list[float]]:
        ...


class ProviderRegistry:
    """Future OpenAI / Anthropic / Gemini / LM Studio / LocalAI plug in here."""

    def __init__(self) -> None:
        self._providers: dict[str, LLMProvider] = {}
        self._active = "ollama"

    def register(self, provider: LLMProvider) -> None:
        self._providers[provider.name] = provider

    def get(self, name: str | None = None) -> LLMProvider:
        key = name or self._active
        if key not in self._providers:
            raise KeyError(f"Unknown provider: {key}")
        return self._providers[key]

    def set_active(self, name: str) -> None:
        if name not in self._providers:
            raise KeyError(name)
        self._active = name
