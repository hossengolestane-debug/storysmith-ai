from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from storysmith.paths import home_dir, logs_dir
from storysmith.services.hardware import profile as hardware_profile
from storysmith.services.jobs import job_public, queue
from storysmith.services.prompts import library
from storysmith.services.store import store

router = APIRouter(prefix="/api", tags=["system"])


@router.get("/health")
async def health() -> dict[str, Any]:
    from storysmith.state import app_state

    ollama = await app_state.ollama.health()
    return {
        "ok": True,
        "privacy": "Manuscripts are processed on this computer. StorySmith never sends your book to a paid cloud API.",
        "ollama": ollama,
        "data_dir": str(home_dir()),
    }


@router.get("/settings")
async def get_settings() -> dict[str, Any]:
    rows = await store.require_catalog().fetchall("SELECT key, value FROM app_settings")
    return {r["key"]: r["value"] for r in rows}


@router.put("/settings")
async def put_settings(body: dict[str, Any]) -> dict[str, Any]:
    for key, value in body.items():
        await store.set_setting(str(key), "" if value is None else str(value))
    return await get_settings()


@router.get("/hardware")
async def hardware() -> dict[str, Any]:
    return hardware_profile()


@router.get("/prompts")
async def prompts() -> list[dict[str, Any]]:
    library.reload()
    return library.list()


@router.get("/prompts/{template_id}")
async def get_prompt(template_id: str) -> dict[str, Any]:
    t = library.get(template_id)
    return {"id": t.id, "version": t.version, "role": t.role, "body": t.body, "path": str(t.path)}


@router.put("/prompts/{template_id}")
async def save_prompt(template_id: str, body: dict[str, Any]) -> dict[str, Any]:
    t = library.save_override(template_id, body.get("body") or "")
    return {"id": t.id, "version": t.version, "role": t.role, "body": t.body, "path": str(t.path)}


@router.get("/diagnostics")
async def diagnostics() -> dict[str, Any]:
    from storysmith.state import app_state

    ollama = await app_state.ollama.health()
    assignments = await store.model_assignments()
    jobs = [job_public(j) for j in queue.list_jobs()]
    log_path = logs_dir() / "storysmith.log"
    tail = ""
    if log_path.exists():
        text = log_path.read_text(encoding="utf-8", errors="replace")
        tail = "\n".join(text.splitlines()[-80:])
    catalog_ok = store.catalog is not None
    return {
        "ollama": ollama,
        "assignments": assignments,
        "context_budget": await store.get_setting("default_context_tokens", "32000"),
        "jobs": jobs,
        "catalog_open": catalog_ok,
        "vector_store": "embedded sqlite + numpy (no external server)",
        "data_dir": str(home_dir()),
        "log_tail": tail,
        "privacy": "Local only. No paid cloud AI required.",
    }


@router.get("/logs")
async def logs() -> dict[str, Any]:
    path = logs_dir() / "storysmith.log"
    if not path.exists():
        return {"lines": []}
    return {"lines": path.read_text(encoding="utf-8", errors="replace").splitlines()[-200:]}
