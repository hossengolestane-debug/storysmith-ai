"""Application settings. All AI traffic stays on the local machine by default."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="STORYSMITH_", extra="ignore")

    host: str = "127.0.0.1"
    port: int = 17890
    ollama_url: str = "http://127.0.0.1:11434"
    debug: bool = False
    cors_origins: str = "http://127.0.0.1:1420,http://localhost:1420,http://127.0.0.1:4173,http://localhost:4173,tauri://localhost,http://tauri.localhost"
    log_manuscript: bool = False
    job_poll_ms: int = 400
    autosave_recovery: bool = True


settings = Settings()
