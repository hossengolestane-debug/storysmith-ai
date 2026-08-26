"""Process-wide runtime state (Ollama client, generation service)."""

from __future__ import annotations

from dataclasses import dataclass, field

from storysmith.ai.ollama import DEFAULT_URL, OllamaProvider
from storysmith.services.generation import GenerationService


@dataclass
class AppState:
    ollama: OllamaProvider = field(default_factory=lambda: OllamaProvider(DEFAULT_URL))
    generation: GenerationService | None = None

    def __post_init__(self) -> None:
        self.generation = GenerationService(self.ollama)


app_state = AppState()
