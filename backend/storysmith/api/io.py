from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from storysmith.api.deps import project_db
from storysmith.paths import backups_dir, library_dir
from storysmith.services.backup import create_archive, create_folder_backup, restore_archive, verify_archive
from storysmith.services.export import export_docx, export_markdown, export_txt
from storysmith.services.store import store
from storysmith.util import new_id, utcnow

router = APIRouter(prefix="/api/projects/{project_id}", tags=["io"])


@router.get("/export/docx")
async def docx(project_id: str) -> Response:
    pdb = await project_db(project_id)
    data = await export_docx(pdb)
    project = await store.get_project(project_id)
    filename = f"{project.get('slug') or 'manuscript'}.docx"
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/export/markdown")
async def markdown(project_id: str) -> Response:
    pdb = await project_db(project_id)
    text = await export_markdown(pdb)
    return Response(content=text, media_type="text/markdown; charset=utf-8")


@router.get("/export/txt")
async def txt(project_id: str) -> Response:
    pdb = await project_db(project_id)
    text = await export_txt(pdb)
    return Response(content=text, media_type="text/plain; charset=utf-8")


@router.post("/backup")
async def backup(project_id: str) -> dict[str, Any]:
    project = await store.get_project(project_id)
    result = create_folder_backup(project["slug"], kind="manual")
    await store.require_catalog().execute(
        "INSERT INTO backups (id, project_id, path, kind, checksum, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (result["id"], project_id, result["path"], "manual", result.get("checksum"), utcnow()),
    )
    return result


@router.post("/archive")
async def archive(project_id: str) -> dict[str, Any]:
    project = await store.get_project(project_id)
    result = create_archive(project["slug"])
    await store.require_catalog().execute(
        "INSERT INTO backups (id, project_id, path, kind, checksum, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (new_id(), project_id, result["path"], "archive", result.get("checksum"), utcnow()),
    )
    return result


@router.get("/backups")
async def list_backups(project_id: str) -> list[dict[str, Any]]:
    return await store.require_catalog().fetchall(
        "SELECT * FROM backups WHERE project_id = ? ORDER BY created_at DESC",
        (project_id,),
    )


restore_router = APIRouter(prefix="/api", tags=["io"])


@restore_router.post("/archive/restore")
async def restore(body: dict[str, Any]) -> dict[str, Any]:
    path = Path(body.get("path") or "")
    if not path.exists():
        # allow filename inside backups dir
        alt = backups_dir() / path.name
        if alt.exists():
            path = alt
        else:
            raise HTTPException(404, "Archive not found")
    try:
        verify_archive(path)
        restored = restore_archive(path)
    except Exception as exc:
        raise HTTPException(400, str(exc)) from exc
    # Re-register in catalog if needed
    from storysmith.db.engine import connect
    from storysmith.db.engine import ProjectDB
    from storysmith.paths import project_db_path

    conn = await connect(project_db_path(restored["slug"]), schema="project")
    pdb = ProjectDB(conn)
    profile = await pdb.fetchone("SELECT * FROM project_profile LIMIT 1")
    await pdb.close()
    if profile:
        existing = await store.require_catalog().fetchone(
            "SELECT id FROM projects WHERE slug = ?", (restored["slug"],)
        )
        if not existing:
            await store.require_catalog().execute(
                """
                INSERT INTO projects (id, slug, title, working_title, language, genre, status)
                VALUES (?, ?, ?, ?, ?, ?, 'restored')
                """,
                (
                    profile["id"],
                    restored["slug"],
                    profile.get("title") or restored["slug"],
                    profile.get("working_title"),
                    profile.get("language") or "en",
                    profile.get("genre"),
                ),
            )
    return restored


@restore_router.get("/library")
async def library() -> dict[str, Any]:
    return {"path": str(library_dir())}
