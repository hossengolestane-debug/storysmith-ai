"""Ollama client: detect, list models, stream, cancel, embeddings."""

from __future__ import annotations

import json
import logging
from typing import Any, AsyncIterator
from urllib.parse import urlparse

import httpx

from storysmith.ai.provider import GenerateRequest, GenerationChunk, LLMProvider

log = logging.getLogger("storysmith.ollama")

DEFAULT_URL = "http://127.0.0.1:11434"


class OllamaProvider(LLMProvider):
    name = "ollama"

    def __init__(self, base_url: str = DEFAULT_URL, timeout: float = 120.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def set_url(self, url: str) -> None:
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("Ollama URL must be an http(s) address")
        self.base_url = url.rstrip("/")

    async def health(self) -> dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=4.0) as client:
                r = await client.get(f"{self.base_url}/api/tags")
                r.raise_for_status()
                data = r.json()
                models = [m.get("name") for m in data.get("models", [])]
                return {
                    "connected": True,
                    "url": self.base_url,
                    "models": models,
                    "model_count": len(models),
                    "status": "connected",
                }
        except Exception as exc:
            log.info("Ollama not detected at %s: %s", self.base_url, type(exc).__name__)
            return {
                "connected": False,
                "url": self.base_url,
                "models": [],
                "model_count": 0,
                "status": "not_detected",
                "error": str(exc),
            }

    async def test_connection(self) -> dict[str, Any]:
        status = await self.health()
        if not status["connected"]:
            return status
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                r = await client.get(f"{self.base_url}/api/version")
                if r.status_code == 200:
                    status["version"] = r.json().get("version")
        except Exception:
            pass
        return status

    async def list_models(self) -> list[dict[str, Any]]:
        async with httpx.AsyncClient(timeout=8.0) as client:
            r = await client.get(f"{self.base_url}/api/tags")
            r.raise_for_status()
            models = []
            for m in r.json().get("models", []):
                models.append(
                    {
                        "name": m.get("name"),
                        "size": m.get("size"),
                        "digest": m.get("digest"),
                        "modified_at": m.get("modified_at"),
                        "family": (m.get("details") or {}).get("family"),
                        "parameter_size": (m.get("details") or {}).get("parameter_size"),
                    }
                )
            return models

    async def generate(self, request: GenerateRequest, cancel_event) -> AsyncIterator[GenerationChunk]:
        payload: dict[str, Any] = {
            "model": request.model,
            "prompt": request.prompt,
            "stream": True,
            "options": {"temperature": request.temperature},
        }
        if request.system:
            payload["system"] = request.system
        if request.max_tokens:
            payload["options"]["num_predict"] = request.max_tokens
        if request.stop:
            payload["options"]["stop"] = request.stop
        if request.json_mode:
            payload["format"] = "json"

        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(self.timeout, connect=5.0)) as client:
                async with client.stream("POST", f"{self.base_url}/api/generate", json=payload) as resp:
                    resp.raise_for_status()
                    async for line in resp.aiter_lines():
                        if cancel_event is not None and cancel_event.is_set():
                            yield GenerationChunk(text="", done=True, error="canceled")
                            return
                        if not line:
                            continue
                        try:
                            data = json.loads(line)
                        except json.JSONDecodeError:
                            continue
                        piece = data.get("response") or ""
                        done = bool(data.get("done"))
                        yield GenerationChunk(text=piece, done=done, model=request.model)
                        if done:
                            return
        except httpx.HTTPError as exc:
            log.info("Ollama generate failed: %s", type(exc).__name__)
            yield GenerationChunk(text="", done=True, error=f"Ollama request failed: {exc}")

    async def embed(self, texts: list[str], model: str | None = None) -> list[list[float]]:
        if not model:
            raise RuntimeError("No embedding model assigned")
        vectors: list[list[float]] = []
        async with httpx.AsyncClient(timeout=60.0) as client:
            for text in texts:
                r = await client.post(
                    f"{self.base_url}/api/embeddings",
                    json={"model": model, "prompt": text},
                )
                r.raise_for_status()
                vectors.append(r.json().get("embedding") or [])
        return vectors
