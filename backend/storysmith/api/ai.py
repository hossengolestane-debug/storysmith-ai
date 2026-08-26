from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from storysmith.api.deps import project_db
from storysmith.services.generation import preview_context
from storysmith.services.jobs import job_public, queue
from storysmith.services.store import store
from storysmith.ai.ollama import OllamaProvider

router = APIRouter(prefix="/api", tags=["ai"])


class UrlBody(BaseModel):
    url: str


class AssignmentBody(BaseModel):
    role: str
    model_name: str | None = None


class GenerateBody(BaseModel):
    job_type: str
    scene_id: str | None = None
    chapter_id: str | None = None
    instruction: str | None = None
    selection: str | None = None
    action: str | None = None
    core_idea: str | None = None
    language: str | None = None
    text: str | None = None
    relationship_changes: list[dict[str, Any]] | None = None


def get_ollama() -> OllamaProvider:
    from storysmith.state import app_state

    return app_state.ollama


@router.get("/ollama/status")
async def ollama_status() -> dict[str, Any]:
    provider = get_ollama()
    url = await store.get_setting("ollama_url")
    if url:
        provider.set_url(url)
    return await provider.health()


@router.post("/ollama/test")
async def ollama_test() -> dict[str, Any]:
    return await get_ollama().test_connection()


@router.put("/ollama/url")
async def set_url(body: UrlBody) -> dict[str, Any]:
    provider = get_ollama()
    try:
        provider.set_url(body.url)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    await store.set_setting("ollama_url", body.url)
    return await provider.health()


@router.get("/ollama/models")
async def models() -> dict[str, Any]:
    provider = get_ollama()
    health = await provider.health()
    listed = []
    if health["connected"]:
        listed = await provider.list_models()
    assignments = await store.model_assignments()
    return {"models": listed, "assignments": assignments, "connected": health["connected"]}


@router.put("/ollama/assignments")
async def assign(body: AssignmentBody) -> dict[str, Any]:
    allowed = {"planning", "writing", "editing", "continuity", "dialogue", "summarization", "embedding"}
    if body.role not in allowed:
        raise HTTPException(400, "Unknown model role")
    await store.set_model(body.role, body.model_name)
    return {"assignments": await store.model_assignments()}


@router.get("/projects/{project_id}/context")
async def context_preview(project_id: str, scene_id: str) -> dict[str, Any]:
    await project_db(project_id)
    return await preview_context(project_id, scene_id)


@router.post("/projects/{project_id}/generate")
async def generate(project_id: str, body: GenerateBody) -> dict[str, Any]:
    await project_db(project_id)
    pdb = await store.open_project(project_id)
    queue.attach_db(project_id, pdb)
    assignments = await store.model_assignments()
    role_map = {
        "generate_chapter": "writing",
        "generate_scene": "writing",
        "continue_scene": "writing",
        "rewrite_chapter": "editing",
        "rewrite_selection": "editing",
        "propose_idea": "planning",
        "extract_memory": "summarization",
    }
    model = assignments.get(role_map.get(body.job_type, "writing"))
    job = await queue.enqueue(project_id, body.job_type, body.model_dump(), model_name=model)
    return job_public(job)


@router.post("/projects/{project_id}/accept")
async def accept(project_id: str, body: dict[str, Any]) -> dict[str, Any]:
    from storysmith.state import app_state

    scene_id = body.get("scene_id")
    text = body.get("text")
    if not scene_id or text is None:
        raise HTTPException(400, "scene_id and text required")
    return await app_state.generation.accept_draft(project_id, scene_id, text, body.get("job_id"))


@router.get("/jobs")
async def list_jobs(project_id: str | None = None) -> list[dict[str, Any]]:
    return [job_public(j) for j in queue.list_jobs(project_id)]


@router.get("/jobs/{job_id}")
async def get_job(job_id: str) -> dict[str, Any]:
    job = queue.get(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return job_public(job)


@router.post("/jobs/{job_id}/cancel")
async def cancel(job_id: str) -> dict[str, Any]:
    if not queue.get(job_id):
        raise HTTPException(404, "Job not found")
    return job_public(await queue.cancel(job_id))


@router.post("/jobs/{job_id}/pause")
async def pause(job_id: str) -> dict[str, Any]:
    if not queue.get(job_id):
        raise HTTPException(404, "Job not found")
    return job_public(await queue.pause(job_id))


@router.post("/jobs/{job_id}/resume")
async def resume(job_id: str) -> dict[str, Any]:
    if not queue.get(job_id):
        raise HTTPException(404, "Job not found")
    return job_public(await queue.resume(job_id))


@router.get("/jobs/{job_id}/stream")
async def stream(job_id: str) -> StreamingResponse:
    job = queue.get(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    q = queue.subscribe(job_id)

    async def events():
        # replay current buffer
        if job.streamed_text:
            yield f"data: {json.dumps({'type': 'replay', 'text': job.streamed_text})}\n\n"
        yield f"data: {json.dumps({'type': 'status', 'status': job.status})}\n\n"
        while True:
            event = await q.get()
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
            if event.get("type") in {"status", "reviewing"} and event.get("status") in {
                "completed",
                "failed",
                "canceled",
                "reviewing",
            }:
                break
            if event.get("type") == "reviewing":
                break

    return StreamingResponse(events(), media_type="text/event-stream")
