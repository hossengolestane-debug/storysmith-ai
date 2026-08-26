from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException

from storysmith.api.deps import manuscript
from storysmith.services.store import store

router = APIRouter(prefix="/api/projects/{project_id}", tags=["studio"])


@router.get("/characters")
async def list_characters(project_id: str) -> list[dict[str, Any]]:
    return await (await manuscript(project_id)).list_characters()


@router.post("/characters")
async def create_character(project_id: str, body: dict[str, Any]) -> dict[str, Any]:
    return await (await manuscript(project_id)).upsert_character(body)


@router.put("/characters/{cid}")
async def update_character(project_id: str, cid: str, body: dict[str, Any]) -> dict[str, Any]:
    try:
        return await (await manuscript(project_id)).upsert_character(body, cid)
    except KeyError:
        raise HTTPException(404, "Character not found")


@router.delete("/characters/{cid}")
async def delete_character(project_id: str, cid: str) -> dict[str, bool]:
    await (await manuscript(project_id)).delete_character(cid)
    return {"ok": True}


@router.get("/relationships")
async def list_rels(project_id: str) -> list[dict[str, Any]]:
    return await (await manuscript(project_id)).list_relationships()


@router.post("/relationships")
async def create_rel(project_id: str, body: dict[str, Any]) -> dict[str, Any]:
    return await (await manuscript(project_id)).upsert_relationship(body)


@router.put("/relationships/{rid}")
async def update_rel(project_id: str, rid: str, body: dict[str, Any]) -> dict[str, Any]:
    return await (await manuscript(project_id)).upsert_relationship(body, rid)


@router.get("/locations")
async def list_locs(project_id: str) -> list[dict[str, Any]]:
    return await (await manuscript(project_id)).list_locations()


@router.post("/locations")
async def create_loc(project_id: str, body: dict[str, Any]) -> dict[str, Any]:
    return await (await manuscript(project_id)).upsert_location(body)


@router.put("/locations/{lid}")
async def update_loc(project_id: str, lid: str, body: dict[str, Any]) -> dict[str, Any]:
    return await (await manuscript(project_id)).upsert_location(body, lid)


@router.get("/objects")
async def list_objects(project_id: str) -> list[dict[str, Any]]:
    return await (await manuscript(project_id)).list_objects()


@router.post("/objects")
async def create_object(project_id: str, body: dict[str, Any]) -> dict[str, Any]:
    return await (await manuscript(project_id)).upsert_object(body)


@router.put("/objects/{oid}")
async def update_object(project_id: str, oid: str, body: dict[str, Any]) -> dict[str, Any]:
    return await (await manuscript(project_id)).upsert_object(body, oid)


@router.get("/secrets")
async def list_secrets(project_id: str) -> list[dict[str, Any]]:
    return await (await manuscript(project_id)).list_secrets()


@router.post("/secrets")
async def create_secret(project_id: str, body: dict[str, Any]) -> dict[str, Any]:
    return await (await manuscript(project_id)).upsert_secret(body)


@router.put("/secrets/{sid}")
async def update_secret(project_id: str, sid: str, body: dict[str, Any]) -> dict[str, Any]:
    return await (await manuscript(project_id)).upsert_secret(body, sid)


@router.get("/threads")
async def list_threads(project_id: str) -> list[dict[str, Any]]:
    return await (await manuscript(project_id)).list_threads()


@router.post("/threads")
async def create_thread(project_id: str, body: dict[str, Any]) -> dict[str, Any]:
    return await (await manuscript(project_id)).upsert_thread(body)


@router.put("/threads/{tid}")
async def update_thread(project_id: str, tid: str, body: dict[str, Any]) -> dict[str, Any]:
    return await (await manuscript(project_id)).upsert_thread(body, tid)


@router.get("/tree")
async def tree(project_id: str) -> dict[str, Any]:
    return await (await manuscript(project_id)).tree()


@router.get("/chapters")
async def chapters(project_id: str) -> list[dict[str, Any]]:
    return await (await manuscript(project_id)).list_chapters()


@router.post("/chapters")
async def create_chapter(project_id: str, body: dict[str, Any]) -> dict[str, Any]:
    chapter = await (await manuscript(project_id)).upsert_chapter(body)
    await store.update_catalog_counts(project_id)
    return chapter


@router.put("/chapters/{cid}")
async def update_chapter(project_id: str, cid: str, body: dict[str, Any]) -> dict[str, Any]:
    return await (await manuscript(project_id)).upsert_chapter(body, cid)


@router.get("/scenes/{sid}")
async def get_scene(project_id: str, sid: str) -> dict[str, Any]:
    scene = await (await manuscript(project_id)).get_scene(sid)
    if not scene:
        raise HTTPException(404, "Scene not found")
    return scene


@router.post("/scenes")
async def create_scene(project_id: str, body: dict[str, Any]) -> dict[str, Any]:
    return await (await manuscript(project_id)).upsert_scene(body)


@router.put("/scenes/{sid}")
async def update_scene(project_id: str, sid: str, body: dict[str, Any]) -> dict[str, Any]:
    try:
        scene = await (await manuscript(project_id)).upsert_scene(body, sid)
        if "content" in body:
            await store.update_catalog_counts(project_id)
        return scene
    except KeyError:
        raise HTTPException(404, "Scene not found")


@router.get("/scenes/{sid}/versions")
async def versions(project_id: str, sid: str) -> list[dict[str, Any]]:
    return await (await manuscript(project_id)).list_versions(sid)


@router.post("/scenes/{sid}/restore")
async def restore(project_id: str, sid: str, body: dict[str, Any]) -> dict[str, Any]:
    try:
        return await (await manuscript(project_id)).restore_version(sid, body["version_id"])
    except KeyError:
        raise HTTPException(404, "Version not found")


@router.get("/scenes/{sid}/comments")
async def comments(project_id: str, sid: str) -> list[dict[str, Any]]:
    return await (await manuscript(project_id)).comments(sid)


@router.post("/scenes/{sid}/comments")
async def add_comment(project_id: str, sid: str, body: dict[str, Any]) -> dict[str, Any]:
    return await (await manuscript(project_id)).add_comment(sid, body.get("body") or "", body.get("quote"))


@router.get("/notes")
async def notes(project_id: str) -> list[dict[str, Any]]:
    return await (await manuscript(project_id)).list_notes()


@router.post("/notes")
async def create_note(project_id: str, body: dict[str, Any]) -> dict[str, Any]:
    return await (await manuscript(project_id)).upsert_note(body)


@router.put("/notes/{nid}")
async def update_note(project_id: str, nid: str, body: dict[str, Any]) -> dict[str, Any]:
    return await (await manuscript(project_id)).upsert_note(body, nid)


@router.get("/research")
async def research(project_id: str) -> list[dict[str, Any]]:
    return await (await manuscript(project_id)).list_research()


@router.post("/research")
async def create_research(project_id: str, body: dict[str, Any]) -> dict[str, Any]:
    return await (await manuscript(project_id)).upsert_research(body)


@router.get("/rules")
async def rules(project_id: str) -> dict[str, Any]:
    ms = await manuscript(project_id)
    return {"rules": await ms.writing_rules(), "forbidden": await ms.forbidden_phrases()}


@router.post("/rules")
async def add_rule(project_id: str, body: dict[str, Any]) -> dict[str, Any]:
    return await (await manuscript(project_id)).add_rule(body.get("rule_text") or "", body.get("kind") or "style")


@router.post("/forbidden")
async def add_forbidden(project_id: str, body: dict[str, Any]) -> dict[str, Any]:
    return await (await manuscript(project_id)).add_forbidden(body.get("phrase") or "")


@router.delete("/forbidden/{fid}")
async def del_forbidden(project_id: str, fid: str) -> dict[str, bool]:
    await (await manuscript(project_id)).delete_forbidden(fid)
    return {"ok": True}


@router.get("/timeline")
async def timeline(project_id: str) -> dict[str, Any]:
    ms = await manuscript(project_id)
    rows = await ms.db.fetchall("SELECT * FROM timeline_events ORDER BY story_day, created_at")
    return {"events": rows, "stub": True, "note": "Full timeline engine is Phase 2. You can still record story-day events here."}


@router.post("/timeline")
async def add_timeline(project_id: str, body: dict[str, Any]) -> dict[str, Any]:
    from storysmith.util import new_id

    ms = await manuscript(project_id)
    eid = new_id()
    await ms.db.execute(
        """
        INSERT INTO timeline_events (id, title, description, story_day, location_id, character_ids, scene_id, chapter_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            eid,
            body.get("title"),
            body.get("description"),
            body.get("story_day"),
            body.get("location_id"),
            None,
            body.get("scene_id"),
            body.get("chapter_id"),
        ),
    )
    return await ms.db.fetchone("SELECT * FROM timeline_events WHERE id = ?", (eid,))  # type: ignore
