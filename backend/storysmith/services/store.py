"""Catalog + project open/create helpers."""

from __future__ import annotations

import json
import re
from typing import Any

from storysmith.db.engine import CatalogDB, ProjectDB, connect
from storysmith.paths import catalog_db_path, project_db_path, project_dir
from storysmith.util import new_id, utcnow, word_count


def slugify(title: str) -> str:
    base = re.sub(r"[^\w\u0600-\u06FF]+", "-", title.strip().lower()).strip("-")
    return (base or "book")[:60]


class AppStore:
    def __init__(self) -> None:
        self.catalog: CatalogDB | None = None
        self.projects: dict[str, ProjectDB] = {}

    async def start(self) -> None:
        conn = await connect(catalog_db_path(), schema="catalog")
        self.catalog = CatalogDB(conn)

    async def close(self) -> None:
        for pdb in self.projects.values():
            await pdb.close()
        self.projects.clear()
        if self.catalog:
            await self.catalog.close()
            self.catalog = None

    def require_catalog(self) -> CatalogDB:
        if not self.catalog:
            raise RuntimeError("Catalog is not open")
        return self.catalog

    async def open_project(self, project_id: str) -> ProjectDB:
        if project_id in self.projects:
            return self.projects[project_id]
        cat = self.require_catalog()
        row = await cat.fetchone("SELECT * FROM projects WHERE id = ?", (project_id,))
        if not row:
            raise KeyError(project_id)
        conn = await connect(project_db_path(row["slug"]), schema="project")
        pdb = ProjectDB(conn)
        self.projects[project_id] = pdb
        await cat.execute(
            "UPDATE projects SET last_opened_at = ? WHERE id = ?",
            (utcnow(), project_id),
        )
        return pdb

    async def list_projects(self) -> list[dict[str, Any]]:
        rows = await self.require_catalog().fetchall(
            "SELECT * FROM projects ORDER BY COALESCE(last_opened_at, updated_at) DESC"
        )
        for row in rows:
            row["secondary_genres"] = json.loads(row["secondary_genres"] or "[]")
        return rows

    async def create_project(self, payload: dict[str, Any]) -> dict[str, Any]:
        cat = self.require_catalog()
        pid = new_id()
        slug = slugify(payload.get("title") or "untitled")
        # uniquify
        existing = await cat.fetchone("SELECT id FROM projects WHERE slug = ?", (slug,))
        if existing:
            slug = f"{slug}-{pid[:8]}"
        secondary = json.dumps(payload.get("secondary_genres") or [], ensure_ascii=False)
        await cat.execute(
            """
            INSERT INTO projects (id, slug, title, working_title, language, genre, secondary_genres)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                pid,
                slug,
                payload["title"],
                payload.get("working_title"),
                payload.get("language") or "en",
                payload.get("genre"),
                secondary,
            ),
        )
        project_dir(slug)
        conn = await connect(project_db_path(slug), schema="project")
        pdb = ProjectDB(conn)
        self.projects[pid] = pdb
        await pdb.execute(
            """
            INSERT INTO project_profile (
                id, title, working_title, language, genre, secondary_genres,
                target_word_count, target_chapters, avg_chapter_length,
                pov, tense, narrative_voice, intensity, core_idea
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                pid,
                payload["title"],
                payload.get("working_title"),
                payload.get("language") or "en",
                payload.get("genre"),
                secondary,
                payload.get("target_word_count"),
                payload.get("target_chapters"),
                payload.get("avg_chapter_length"),
                payload.get("pov"),
                payload.get("tense"),
                payload.get("narrative_voice"),
                json.dumps(payload.get("intensity") or {}, ensure_ascii=False),
                payload.get("core_idea"),
            ),
        )
        await pdb.execute(
            """
            INSERT INTO story_bibles (id, premise, genre, themes, central_conflict, locked_fields)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                new_id(),
                payload.get("core_idea"),
                payload.get("genre"),
                "",
                "",
                json.dumps([]),
            ),
        )
        # Default first act + chapter + scene so the editor is usable immediately.
        act_id = new_id()
        await pdb.execute(
            "INSERT INTO acts (id, number, title, purpose, sort_order) VALUES (?, 1, 'Act I', '', 0)",
            (act_id,),
        )
        ch_id = new_id()
        await pdb.execute(
            """
            INSERT INTO chapters (id, act_id, number, title, purpose, status, sort_order)
            VALUES (?, ?, 1, 'Chapter 1', '', 'planned', 0)
            """,
            (ch_id, act_id),
        )
        await pdb.execute(
            """
            INSERT INTO scenes (id, chapter_id, number, title, purpose, status, content, sort_order)
            VALUES (?, ?, 1, 'Opening', '', 'planned', '', 0)
            """,
            (new_id(), ch_id),
        )
        await cat.execute(
            "UPDATE projects SET chapter_count = 1, updated_at = ? WHERE id = ?",
            (utcnow(), pid),
        )
        return await self.get_project(pid)

    async def get_project(self, project_id: str) -> dict[str, Any]:
        row = await self.require_catalog().fetchone(
            "SELECT * FROM projects WHERE id = ?", (project_id,)
        )
        if not row:
            raise KeyError(project_id)
        row["secondary_genres"] = json.loads(row["secondary_genres"] or "[]")
        pdb = await self.open_project(project_id)
        profile = await pdb.fetchone("SELECT * FROM project_profile WHERE id = ?", (project_id,))
        if profile:
            profile["intensity"] = json.loads(profile.get("intensity") or "{}")
            profile["secondary_genres"] = json.loads(profile.get("secondary_genres") or "[]")
            profile.pop("password_hash", None)
        row["profile"] = profile
        row["path"] = str(project_dir(row["slug"]))
        return row

    async def update_catalog_counts(self, project_id: str) -> None:
        pdb = await self.open_project(project_id)
        scenes = await pdb.fetchall("SELECT content FROM scenes")
        words = sum(word_count(s.get("content")) for s in scenes)
        chapters = await pdb.fetchone("SELECT COUNT(*) AS n FROM chapters")
        await self.require_catalog().execute(
            "UPDATE projects SET word_count = ?, chapter_count = ?, updated_at = ? WHERE id = ?",
            (words, (chapters or {}).get("n") or 0, utcnow(), project_id),
        )

    async def get_setting(self, key: str, default: str | None = None) -> str | None:
        row = await self.require_catalog().fetchone(
            "SELECT value FROM app_settings WHERE key = ?", (key,)
        )
        return row["value"] if row else default

    async def set_setting(self, key: str, value: str) -> None:
        await self.require_catalog().execute(
            "INSERT INTO app_settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )

    async def model_assignments(self) -> dict[str, str | None]:
        rows = await self.require_catalog().fetchall("SELECT role, model_name FROM ai_model_assignments")
        return {r["role"]: r["model_name"] for r in rows}

    async def set_model(self, role: str, model_name: str | None) -> None:
        await self.require_catalog().execute(
            """
            INSERT INTO ai_model_assignments (role, model_name, updated_at)
            VALUES (?, ?, datetime('now'))
            ON CONFLICT(role) DO UPDATE SET model_name = excluded.model_name, updated_at = datetime('now')
            """,
            (role, model_name),
        )


store = AppStore()
