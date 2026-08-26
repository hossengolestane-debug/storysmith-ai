from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from storysmith.api.deps import manuscript, project_db
from storysmith.services.encryption import hash_password, verify_password
from storysmith.services.store import store

router = APIRouter(prefix="/api/projects", tags=["projects"])


class Intensity(BaseModel):
    romance: int = 0
    drama: int = 0
    mystery: int = 0
    humor: int = 0
    action: int = 0
    suspense: int = 0
    emotional: int = 0


class NewBook(BaseModel):
    title: str
    working_title: str | None = None
    language: str = "en"
    genre: str | None = None
    secondary_genres: list[str] = Field(default_factory=list)
    target_word_count: int | None = None
    target_chapters: int | None = None
    avg_chapter_length: int | None = None
    pov: str | None = None
    tense: str | None = None
    narrative_voice: str | None = None
    intensity: Intensity | None = None
    core_idea: str | None = None


class PasswordBody(BaseModel):
    password: str


@router.get("")
async def list_projects() -> list[dict[str, Any]]:
    return await store.list_projects()


@router.post("")
async def create_project(body: NewBook) -> dict[str, Any]:
    payload = body.model_dump()
    return await store.create_project(payload)


@router.get("/{project_id}")
async def get_project(project_id: str) -> dict[str, Any]:
    try:
        return await store.get_project(project_id)
    except KeyError:
        raise HTTPException(404, "Project not found")


@router.put("/{project_id}")
async def update_project(project_id: str, body: dict[str, Any]) -> dict[str, Any]:
    pdb = await project_db(project_id)
    profile = await pdb.fetchone("SELECT * FROM project_profile WHERE id = ?", (project_id,))
    if not profile:
        raise HTTPException(404, "Profile missing")
    allowed = {
        "title",
        "working_title",
        "language",
        "genre",
        "pov",
        "tense",
        "narrative_voice",
        "core_idea",
        "target_word_count",
        "target_chapters",
        "avg_chapter_length",
    }
    sets = []
    params: list[Any] = []
    for key in allowed:
        if key in body:
            sets.append(f"{key} = ?")
            params.append(body[key])
    if "secondary_genres" in body:
        import json

        sets.append("secondary_genres = ?")
        params.append(json.dumps(body["secondary_genres"], ensure_ascii=False))
    if "intensity" in body:
        import json

        sets.append("intensity = ?")
        params.append(json.dumps(body["intensity"], ensure_ascii=False))
    if sets:
        sets.append("updated_at = datetime('now')")
        params.append(project_id)
        await pdb.execute(f"UPDATE project_profile SET {', '.join(sets)} WHERE id = ?", params)
        if "title" in body:
            await store.require_catalog().execute(
                "UPDATE projects SET title = ?, updated_at = datetime('now') WHERE id = ?",
                (body["title"], project_id),
            )
    return await store.get_project(project_id)


@router.post("/{project_id}/password")
async def set_password(project_id: str, body: PasswordBody) -> dict[str, Any]:
    pdb = await project_db(project_id)
    hashed = hash_password(body.password)
    await pdb.execute(
        "UPDATE project_profile SET password_hash = ? WHERE id = ?",
        (hashed, project_id),
    )
    await store.require_catalog().execute(
        "UPDATE projects SET password_protected = 1 WHERE id = ?",
        (project_id,),
    )
    return {"ok": True, "password_protected": True}


@router.post("/{project_id}/unlock")
async def unlock(project_id: str, body: PasswordBody) -> dict[str, Any]:
    pdb = await project_db(project_id)
    row = await pdb.fetchone("SELECT password_hash FROM project_profile WHERE id = ?", (project_id,))
    if not row or not row.get("password_hash"):
        return {"ok": True, "unlocked": True}
    if not verify_password(body.password, row["password_hash"]):
        raise HTTPException(403, "Incorrect password")
    return {"ok": True, "unlocked": True}


@router.get("/{project_id}/dashboard")
async def dashboard(project_id: str) -> dict[str, Any]:
    ms = await manuscript(project_id)
    return await ms.dashboard()


@router.get("/{project_id}/bible")
async def get_bible(project_id: str) -> dict[str, Any]:
    return await (await manuscript(project_id)).bible()


@router.put("/{project_id}/bible")
async def put_bible(project_id: str, body: dict[str, Any]) -> dict[str, Any]:
    return await (await manuscript(project_id)).update_bible(body)


@router.post("/{project_id}/bible/lock")
async def lock_field(project_id: str, body: dict[str, Any]) -> dict[str, Any]:
    field = body.get("field")
    if not field:
        raise HTTPException(400, "field required")
    return await (await manuscript(project_id)).lock_bible_field(field, bool(body.get("locked", True)))
