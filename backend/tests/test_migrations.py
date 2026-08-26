from __future__ import annotations

from pathlib import Path

import aiosqlite
import pytest

from storysmith.db.migrate import apply_migrations, current_version


@pytest.mark.asyncio
async def test_catalog_and_project_migrations(tmp_path: Path):
    cat = tmp_path / "catalog.db"
    proj = tmp_path / "project.db"
    async with aiosqlite.connect(cat) as conn:
        applied = await apply_migrations(conn, "catalog")
        assert 1 in applied
        again = await apply_migrations(conn, "catalog")
        assert again == []
        assert await current_version(conn) >= 1
        cur = await conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = {row[0] for row in await cur.fetchall()}
        assert "projects" in tables
        assert "ai_model_assignments" in tables

    async with aiosqlite.connect(proj) as conn:
        applied = await apply_migrations(conn, "project")
        assert 1 in applied
        cur = await conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = {row[0] for row in await cur.fetchall()}
        for required in (
            "story_bibles",
            "characters",
            "relationships",
            "locations",
            "objects",
            "secrets",
            "plot_threads",
            "chapters",
            "scenes",
            "scene_versions",
            "memories",
            "embeddings",
            "generation_jobs",
            "continuity_issues",
            "timeline_events",
            "research_documents",
        ):
            assert required in tables
