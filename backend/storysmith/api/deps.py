from __future__ import annotations

from fastapi import HTTPException

from storysmith.db.engine import ProjectDB
from storysmith.services.manuscript import ManuscriptService
from storysmith.services.store import store


async def project_db(project_id: str) -> ProjectDB:
    try:
        return await store.open_project(project_id)
    except KeyError:
        raise HTTPException(404, "Project not found") from None


async def manuscript(project_id: str) -> ManuscriptService:
    return ManuscriptService(await project_db(project_id))
