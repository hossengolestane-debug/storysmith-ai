"""Manuscript, bible, character, and world persistence."""

from __future__ import annotations

import json
from typing import Any

from storysmith.db.engine import ProjectDB
from storysmith.paths import recovery_dir
from storysmith.services.persian import is_rtl_language
from storysmith.util import new_id, word_count


BIBLE_FIELDS = [
    "premise",
    "genre",
    "themes",
    "central_conflict",
    "emotional_core",
    "romantic_arc",
    "mystery_arc",
    "main_question",
    "story_promise",
    "tone",
    "narrative_style",
    "ending_direction",
    "major_twists",
    "inviolable_rules",
]


def _json_list(value: Any) -> list:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    try:
        parsed = json.loads(value)
        return parsed if isinstance(parsed, list) else []
    except json.JSONDecodeError:
        return []


class ManuscriptService:
    def __init__(self, db: ProjectDB):
        self.db = db

    async def bible(self) -> dict[str, Any]:
        row = await self.db.fetchone("SELECT * FROM story_bibles LIMIT 1")
        if not row:
            return {}
        row["locked_fields"] = _json_list(row.get("locked_fields"))
        return row

    async def update_bible(self, payload: dict[str, Any]) -> dict[str, Any]:
        current = await self.bible()
        locked = set(current.get("locked_fields") or [])
        if "locked_fields" in payload:
            locked = set(payload["locked_fields"] or [])
        sets = ["locked_fields = ?", "updated_at = datetime('now')"]
        params: list[Any] = [json.dumps(sorted(locked))]
        for field in BIBLE_FIELDS:
            if field not in payload:
                continue
            if field in locked and field != "locked_fields":
                # User can still edit locked fields manually; AI paths must not call this
                # with those keys. Manual updates are allowed.
                pass
            sets.append(f"{field} = ?")
            params.append(payload[field])
        params.append(current["id"])
        await self.db.execute(f"UPDATE story_bibles SET {', '.join(sets)} WHERE id = ?", params)
        return await self.bible()

    async def lock_bible_field(self, field: str, locked: bool) -> dict[str, Any]:
        current = await self.bible()
        fields = set(current.get("locked_fields") or [])
        if locked:
            fields.add(field)
        else:
            fields.discard(field)
        await self.db.execute(
            "UPDATE story_bibles SET locked_fields = ? WHERE id = ?",
            (json.dumps(sorted(fields)), current["id"]),
        )
        return await self.bible()

    async def list_characters(self) -> list[dict[str, Any]]:
        return await self.db.fetchall("SELECT * FROM characters ORDER BY sort_order, name")

    async def get_character(self, cid: str) -> dict[str, Any] | None:
        return await self.db.fetchone("SELECT * FROM characters WHERE id = ?", (cid,))

    async def upsert_character(self, payload: dict[str, Any], cid: str | None = None) -> dict[str, Any]:
        if cid:
            existing = await self.get_character(cid)
            if not existing:
                raise KeyError(cid)
            fields = [
                "name",
                "role",
                "identity",
                "appearance",
                "personality",
                "psychology",
                "story_goal",
                "motivation",
                "conflict",
                "secret",
                "arc_beginning",
                "arc_middle",
                "arc_final",
                "voice_speech_length",
                "voice_humor",
                "voice_sarcasm",
                "voice_formality",
                "voice_aggression",
                "voice_emotional_openness",
                "favorite_expressions",
                "forbidden_expressions",
                "status",
                "knowledge_notes",
                "locked",
            ]
            sets = []
            params: list[Any] = []
            for f in fields:
                if f in payload:
                    sets.append(f"{f} = ?")
                    params.append(payload[f])
            sets.append("updated_at = datetime('now')")
            params.append(cid)
            await self.db.execute(f"UPDATE characters SET {', '.join(sets)} WHERE id = ?", params)
            return await self.get_character(cid)  # type: ignore[return-value]
        cid = new_id()
        await self.db.execute(
            """
            INSERT INTO characters (
                id, name, role, identity, appearance, personality, psychology,
                story_goal, motivation, conflict, secret, arc_beginning, arc_middle, arc_final,
                voice_speech_length, voice_humor, voice_sarcasm, voice_formality,
                voice_aggression, voice_emotional_openness, favorite_expressions,
                forbidden_expressions, status, locked
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                cid,
                payload.get("name") or "Unnamed",
                payload.get("role"),
                payload.get("identity"),
                payload.get("appearance"),
                payload.get("personality"),
                payload.get("psychology"),
                payload.get("story_goal"),
                payload.get("motivation"),
                payload.get("conflict"),
                payload.get("secret"),
                payload.get("arc_beginning"),
                payload.get("arc_middle"),
                payload.get("arc_final"),
                payload.get("voice_speech_length", 5),
                payload.get("voice_humor", 5),
                payload.get("voice_sarcasm", 5),
                payload.get("voice_formality", 5),
                payload.get("voice_aggression", 3),
                payload.get("voice_emotional_openness", 5),
                payload.get("favorite_expressions"),
                payload.get("forbidden_expressions"),
                payload.get("status") or "alive",
                1 if payload.get("locked") else 0,
            ),
        )
        return await self.get_character(cid)  # type: ignore[return-value]

    async def delete_character(self, cid: str) -> None:
        await self.db.execute("DELETE FROM characters WHERE id = ?", (cid,))

    async def list_relationships(self) -> list[dict[str, Any]]:
        return await self.db.fetchall("SELECT * FROM relationships")

    async def upsert_relationship(self, payload: dict[str, Any], rid: str | None = None) -> dict[str, Any]:
        if rid:
            fields = ["label", "trust", "attraction", "conflict", "respect", "fear", "intimacy", "notes", "locked"]
            sets = ["updated_at = datetime('now')"]
            params: list[Any] = []
            for f in fields:
                if f in payload:
                    sets.append(f"{f} = ?")
                    params.append(payload[f])
            params.append(rid)
            await self.db.execute(f"UPDATE relationships SET {', '.join(sets)} WHERE id = ?", params)
            return await self.db.fetchone("SELECT * FROM relationships WHERE id = ?", (rid,))  # type: ignore
        rid = new_id()
        await self.db.execute(
            """
            INSERT INTO relationships (
                id, from_character_id, to_character_id, label, trust, attraction,
                conflict, respect, fear, intimacy, notes, locked
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                rid,
                payload["from_character_id"],
                payload["to_character_id"],
                payload.get("label"),
                payload.get("trust", 50),
                payload.get("attraction", 0),
                payload.get("conflict", 0),
                payload.get("respect", 50),
                payload.get("fear", 0),
                payload.get("intimacy", 0),
                payload.get("notes"),
                1 if payload.get("locked") else 0,
            ),
        )
        return await self.db.fetchone("SELECT * FROM relationships WHERE id = ?", (rid,))  # type: ignore

    async def list_locations(self) -> list[dict[str, Any]]:
        return await self.db.fetchall("SELECT * FROM locations ORDER BY name")

    async def upsert_location(self, payload: dict[str, Any], lid: str | None = None) -> dict[str, Any]:
        if lid:
            await self.db.execute(
                "UPDATE locations SET name = COALESCE(?, name), description = COALESCE(?, description), region = COALESCE(?, region), notes = COALESCE(?, notes), locked = COALESCE(?, locked) WHERE id = ?",
                (
                    payload.get("name"),
                    payload.get("description"),
                    payload.get("region"),
                    payload.get("notes"),
                    payload.get("locked"),
                    lid,
                ),
            )
            return await self.db.fetchone("SELECT * FROM locations WHERE id = ?", (lid,))  # type: ignore
        lid = new_id()
        await self.db.execute(
            "INSERT INTO locations (id, name, description, region, notes, locked) VALUES (?, ?, ?, ?, ?, ?)",
            (
                lid,
                payload.get("name") or "Unnamed place",
                payload.get("description"),
                payload.get("region"),
                payload.get("notes"),
                1 if payload.get("locked") else 0,
            ),
        )
        return await self.db.fetchone("SELECT * FROM locations WHERE id = ?", (lid,))  # type: ignore

    async def list_objects(self) -> list[dict[str, Any]]:
        return await self.db.fetchall("SELECT * FROM objects ORDER BY name")

    async def upsert_object(self, payload: dict[str, Any], oid: str | None = None) -> dict[str, Any]:
        if oid:
            await self.db.execute(
                """
                UPDATE objects SET name = COALESCE(?, name), description = COALESCE(?, description),
                    current_location_id = COALESCE(?, current_location_id),
                    owner_character_id = COALESCE(?, owner_character_id),
                    status = COALESCE(?, status), locked = COALESCE(?, locked)
                WHERE id = ?
                """,
                (
                    payload.get("name"),
                    payload.get("description"),
                    payload.get("current_location_id"),
                    payload.get("owner_character_id"),
                    payload.get("status"),
                    payload.get("locked"),
                    oid,
                ),
            )
            return await self.db.fetchone("SELECT * FROM objects WHERE id = ?", (oid,))  # type: ignore
        oid = new_id()
        await self.db.execute(
            """
            INSERT INTO objects (id, name, description, current_location_id, owner_character_id, status, locked)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                oid,
                payload.get("name") or "Object",
                payload.get("description"),
                payload.get("current_location_id"),
                payload.get("owner_character_id"),
                payload.get("status") or "present",
                1 if payload.get("locked") else 0,
            ),
        )
        return await self.db.fetchone("SELECT * FROM objects WHERE id = ?", (oid,))  # type: ignore

    async def list_secrets(self) -> list[dict[str, Any]]:
        rows = await self.db.fetchall("SELECT * FROM secrets ORDER BY created_at")
        for r in rows:
            r["known_by"] = _json_list(r.get("known_by"))
        return rows

    async def upsert_secret(self, payload: dict[str, Any], sid: str | None = None) -> dict[str, Any]:
        known = json.dumps(payload.get("known_by") or [])
        if sid:
            await self.db.execute(
                """
                UPDATE secrets SET title = COALESCE(?, title), content = COALESCE(?, content),
                    revealed = COALESCE(?, revealed), known_by = COALESCE(?, known_by),
                    importance = COALESCE(?, importance), locked = COALESCE(?, locked)
                WHERE id = ?
                """,
                (
                    payload.get("title"),
                    payload.get("content"),
                    payload.get("revealed"),
                    known if "known_by" in payload else None,
                    payload.get("importance"),
                    payload.get("locked"),
                    sid,
                ),
            )
            return (await self.list_secrets() and next(s for s in await self.list_secrets() if s["id"] == sid))
        sid = new_id()
        await self.db.execute(
            """
            INSERT INTO secrets (id, title, content, revealed, known_by, importance, locked)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                sid,
                payload.get("title") or "Secret",
                payload.get("content"),
                1 if payload.get("revealed") else 0,
                known,
                payload.get("importance", 7),
                1 if payload.get("locked") else 0,
            ),
        )
        rows = await self.list_secrets()
        return next(s for s in rows if s["id"] == sid)

    async def list_threads(self) -> list[dict[str, Any]]:
        return await self.db.fetchall("SELECT * FROM plot_threads ORDER BY created_at")

    async def upsert_thread(self, payload: dict[str, Any], tid: str | None = None) -> dict[str, Any]:
        if tid:
            await self.db.execute(
                "UPDATE plot_threads SET title = COALESCE(?, title), description = COALESCE(?, description), status = COALESCE(?, status), importance = COALESCE(?, importance) WHERE id = ?",
                (payload.get("title"), payload.get("description"), payload.get("status"), payload.get("importance"), tid),
            )
            return await self.db.fetchone("SELECT * FROM plot_threads WHERE id = ?", (tid,))  # type: ignore
        tid = new_id()
        await self.db.execute(
            "INSERT INTO plot_threads (id, title, description, status, importance) VALUES (?, ?, ?, ?, ?)",
            (tid, payload.get("title") or "Thread", payload.get("description"), payload.get("status") or "open", payload.get("importance", 5)),
        )
        return await self.db.fetchone("SELECT * FROM plot_threads WHERE id = ?", (tid,))  # type: ignore

    async def tree(self) -> dict[str, Any]:
        acts = await self.db.fetchall("SELECT * FROM acts ORDER BY sort_order, number")
        chapters = await self.db.fetchall("SELECT * FROM chapters ORDER BY sort_order, number")
        scenes = await self.db.fetchall(
            "SELECT id, chapter_id, number, title, status, word_count, pov_character_id, location_id, purpose FROM scenes ORDER BY sort_order, number"
        )
        return {"acts": acts, "chapters": chapters, "scenes": scenes}

    async def list_chapters(self) -> list[dict[str, Any]]:
        return await self.db.fetchall("SELECT * FROM chapters ORDER BY sort_order, number")

    async def upsert_chapter(self, payload: dict[str, Any], cid: str | None = None) -> dict[str, Any]:
        if cid:
            fields = [
                "title",
                "purpose",
                "change_summary",
                "conflict",
                "outcome",
                "momentum",
                "pov_character_id",
                "status",
                "target_words",
                "act_id",
                "number",
            ]
            sets = ["updated_at = datetime('now')"]
            params: list[Any] = []
            for f in fields:
                if f in payload:
                    sets.append(f"{f} = ?")
                    params.append(payload[f])
            params.append(cid)
            await self.db.execute(f"UPDATE chapters SET {', '.join(sets)} WHERE id = ?", params)
            return await self.db.fetchone("SELECT * FROM chapters WHERE id = ?", (cid,))  # type: ignore
        cid = new_id()
        number_row = await self.db.fetchone("SELECT COALESCE(MAX(number), 0) + 1 AS n FROM chapters")
        number = payload.get("number") or (number_row or {}).get("n") or 1
        await self.db.execute(
            """
            INSERT INTO chapters (id, act_id, number, title, purpose, change_summary, conflict, outcome, momentum, pov_character_id, status, target_words, sort_order)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                cid,
                payload.get("act_id"),
                number,
                payload.get("title") or f"Chapter {number}",
                payload.get("purpose"),
                payload.get("change_summary"),
                payload.get("conflict"),
                payload.get("outcome"),
                payload.get("momentum"),
                payload.get("pov_character_id"),
                payload.get("status") or "planned",
                payload.get("target_words"),
                number,
            ),
        )
        # First scene
        await self.db.execute(
            """
            INSERT INTO scenes (id, chapter_id, number, title, purpose, status, content, sort_order)
            VALUES (?, ?, 1, 'Scene 1', ?, 'planned', '', 0)
            """,
            (new_id(), cid, payload.get("purpose")),
        )
        return await self.db.fetchone("SELECT * FROM chapters WHERE id = ?", (cid,))  # type: ignore

    async def get_scene(self, sid: str) -> dict[str, Any] | None:
        row = await self.db.fetchone("SELECT * FROM scenes WHERE id = ?", (sid,))
        if row:
            row["involved_character_ids"] = _json_list(row.get("involved_character_ids"))
        return row

    async def upsert_scene(self, payload: dict[str, Any], sid: str | None = None) -> dict[str, Any]:
        if sid:
            existing = await self.get_scene(sid)
            if not existing:
                raise KeyError(sid)
            fields = [
                "title",
                "pov_character_id",
                "location_id",
                "purpose",
                "conflict",
                "emotion",
                "hook",
                "narrative_function",
                "target_words",
                "plan_notes",
                "status",
                "number",
            ]
            sets = ["updated_at = datetime('now')"]
            params: list[Any] = []
            for f in fields:
                if f in payload:
                    sets.append(f"{f} = ?")
                    params.append(payload[f])
            if "involved_character_ids" in payload:
                sets.append("involved_character_ids = ?")
                params.append(json.dumps(payload["involved_character_ids"]))
            if "content" in payload:
                content = payload["content"] or ""
                sets.append("content = ?")
                params.append(content)
                sets.append("word_count = ?")
                params.append(word_count(content))
                await self._write_recovery(sid, content)
            params.append(sid)
            await self.db.execute(f"UPDATE scenes SET {', '.join(sets)} WHERE id = ?", params)
            await self._refresh_chapter_words(existing["chapter_id"])
            return await self.get_scene(sid)  # type: ignore
        sid = new_id()
        chapter_id = payload["chapter_id"]
        number_row = await self.db.fetchone(
            "SELECT COALESCE(MAX(number), 0) + 1 AS n FROM scenes WHERE chapter_id = ?",
            (chapter_id,),
        )
        number = payload.get("number") or (number_row or {}).get("n") or 1
        await self.db.execute(
            """
            INSERT INTO scenes (
                id, chapter_id, number, title, pov_character_id, location_id, purpose, conflict,
                emotion, hook, narrative_function, target_words, content, plan_notes, status,
                involved_character_ids, sort_order, word_count
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                sid,
                chapter_id,
                number,
                payload.get("title") or f"Scene {number}",
                payload.get("pov_character_id"),
                payload.get("location_id"),
                payload.get("purpose"),
                payload.get("conflict"),
                payload.get("emotion"),
                payload.get("hook"),
                payload.get("narrative_function"),
                payload.get("target_words"),
                payload.get("content") or "",
                payload.get("plan_notes"),
                payload.get("status") or "planned",
                json.dumps(payload.get("involved_character_ids") or []),
                number,
                word_count(payload.get("content")),
            ),
        )
        return await self.get_scene(sid)  # type: ignore

    async def save_scene_content(self, sid: str, content: str) -> dict[str, Any]:
        return await self.upsert_scene({"content": content}, sid)

    async def add_version(self, scene_id: str, content: str, source: str, note: str | None = None) -> dict[str, Any]:
        row = await self.db.fetchone(
            "SELECT COALESCE(MAX(version_number), 0) + 1 AS n FROM scene_versions WHERE scene_id = ?",
            (scene_id,),
        )
        vid = new_id()
        await self.db.execute(
            "INSERT INTO scene_versions (id, scene_id, version_number, content, source, note) VALUES (?, ?, ?, ?, ?, ?)",
            (vid, scene_id, (row or {}).get("n") or 1, content, source, note),
        )
        return await self.db.fetchone("SELECT * FROM scene_versions WHERE id = ?", (vid,))  # type: ignore

    async def list_versions(self, scene_id: str) -> list[dict[str, Any]]:
        return await self.db.fetchall(
            "SELECT id, scene_id, version_number, source, note, created_at, length(content) AS chars FROM scene_versions WHERE scene_id = ? ORDER BY version_number DESC",
            (scene_id,),
        )

    async def restore_version(self, scene_id: str, version_id: str) -> dict[str, Any]:
        ver = await self.db.fetchone(
            "SELECT * FROM scene_versions WHERE id = ? AND scene_id = ?",
            (version_id, scene_id),
        )
        if not ver:
            raise KeyError(version_id)
        current = await self.get_scene(scene_id)
        if current and current.get("content"):
            await self.add_version(scene_id, current["content"], "manual", "pre-restore snapshot")
        return await self.save_scene_content(scene_id, ver["content"] or "")

    async def list_notes(self, include_private: bool = True) -> list[dict[str, Any]]:
        if include_private:
            return await self.db.fetchall("SELECT * FROM notes ORDER BY updated_at DESC")
        return await self.db.fetchall("SELECT * FROM notes WHERE private = 0 ORDER BY updated_at DESC")

    async def upsert_note(self, payload: dict[str, Any], nid: str | None = None) -> dict[str, Any]:
        if nid:
            await self.db.execute(
                "UPDATE notes SET title = COALESCE(?, title), body = COALESCE(?, body), kind = COALESCE(?, kind), private = COALESCE(?, private), updated_at = datetime('now') WHERE id = ?",
                (payload.get("title"), payload.get("body"), payload.get("kind"), payload.get("private"), nid),
            )
            return await self.db.fetchone("SELECT * FROM notes WHERE id = ?", (nid,))  # type: ignore
        nid = new_id()
        await self.db.execute(
            "INSERT INTO notes (id, title, body, kind, private) VALUES (?, ?, ?, ?, ?)",
            (
                nid,
                payload.get("title") or "Note",
                payload.get("body"),
                payload.get("kind") or "note",
                1 if payload.get("private") else 0,
            ),
        )
        return await self.db.fetchone("SELECT * FROM notes WHERE id = ?", (nid,))  # type: ignore

    async def list_research(self) -> list[dict[str, Any]]:
        return await self.db.fetchall("SELECT * FROM research_documents ORDER BY created_at DESC")

    async def upsert_research(self, payload: dict[str, Any], rid: str | None = None) -> dict[str, Any]:
        if rid:
            await self.db.execute(
                "UPDATE research_documents SET title = COALESCE(?, title), body = COALESCE(?, body), source = COALESCE(?, source) WHERE id = ?",
                (payload.get("title"), payload.get("body"), payload.get("source"), rid),
            )
            return await self.db.fetchone("SELECT * FROM research_documents WHERE id = ?", (rid,))  # type: ignore
        rid = new_id()
        await self.db.execute(
            "INSERT INTO research_documents (id, title, body, source) VALUES (?, ?, ?, ?)",
            (rid, payload.get("title") or "Research", payload.get("body"), payload.get("source")),
        )
        return await self.db.fetchone("SELECT * FROM research_documents WHERE id = ?", (rid,))  # type: ignore

    async def writing_rules(self) -> list[dict[str, Any]]:
        return await self.db.fetchall("SELECT * FROM writing_rules")

    async def add_rule(self, rule_text: str, kind: str = "style") -> dict[str, Any]:
        rid = new_id()
        await self.db.execute(
            "INSERT INTO writing_rules (id, rule_text, kind) VALUES (?, ?, ?)",
            (rid, rule_text, kind),
        )
        return await self.db.fetchone("SELECT * FROM writing_rules WHERE id = ?", (rid,))  # type: ignore

    async def forbidden_phrases(self) -> list[dict[str, Any]]:
        return await self.db.fetchall("SELECT * FROM forbidden_phrases")

    async def add_forbidden(self, phrase: str) -> dict[str, Any]:
        fid = new_id()
        await self.db.execute("INSERT INTO forbidden_phrases (id, phrase) VALUES (?, ?)", (fid, phrase))
        return await self.db.fetchone("SELECT * FROM forbidden_phrases WHERE id = ?", (fid,))  # type: ignore

    async def delete_forbidden(self, fid: str) -> None:
        await self.db.execute("DELETE FROM forbidden_phrases WHERE id = ?", (fid,))

    async def comments(self, scene_id: str) -> list[dict[str, Any]]:
        return await self.db.fetchall(
            "SELECT * FROM editor_comments WHERE scene_id = ? ORDER BY created_at",
            (scene_id,),
        )

    async def add_comment(self, scene_id: str, body: str, quote: str | None = None) -> dict[str, Any]:
        cid = new_id()
        await self.db.execute(
            "INSERT INTO editor_comments (id, scene_id, quote, body) VALUES (?, ?, ?, ?)",
            (cid, scene_id, quote, body),
        )
        return await self.db.fetchone("SELECT * FROM editor_comments WHERE id = ?", (cid,))  # type: ignore

    async def dashboard(self, language: str = "en") -> dict[str, Any]:
        words = await self.db.fetchone("SELECT COALESCE(SUM(word_count), 0) AS n FROM scenes")
        chapters = await self.db.fetchone("SELECT COUNT(*) AS n FROM chapters")
        characters = await self.db.fetchone("SELECT COUNT(*) AS n FROM characters")
        threads = await self.db.fetchone("SELECT COUNT(*) AS n FROM plot_threads WHERE status = 'open'")
        warnings = await self.db.fetchone("SELECT COUNT(*) AS n FROM continuity_issues WHERE resolved = 0")
        profile = await self.db.fetchone("SELECT * FROM project_profile LIMIT 1")
        target = (profile or {}).get("target_word_count") or 0
        total_words = (words or {}).get("n") or 0
        progress = round((total_words / target) * 100, 1) if target else 0.0
        return {
            "words": total_words,
            "chapters": (chapters or {}).get("n") or 0,
            "characters": (characters or {}).get("n") or 0,
            "open_threads": (threads or {}).get("n") or 0,
            "continuity_warnings": (warnings or {}).get("n") or 0,
            "target_word_count": target,
            "progress_pct": min(progress, 100.0),
            "rtl": is_rtl_language((profile or {}).get("language")),
            "language": (profile or {}).get("language"),
            "title": (profile or {}).get("title"),
        }

    async def _refresh_chapter_words(self, chapter_id: str) -> None:
        row = await self.db.fetchone(
            "SELECT COALESCE(SUM(word_count), 0) AS n FROM scenes WHERE chapter_id = ?",
            (chapter_id,),
        )
        await self.db.execute(
            "UPDATE chapters SET word_count = ?, updated_at = datetime('now') WHERE id = ?",
            ((row or {}).get("n") or 0, chapter_id),
        )

    async def _write_recovery(self, scene_id: str, content: str) -> None:
        await self.db.execute(
            "INSERT INTO recovery_journal (id, scene_id, content) VALUES (?, ?, ?)",
            (new_id(), scene_id, content),
        )
        path = recovery_dir() / f"{scene_id}.md"
        path.write_text(content or "", encoding="utf-8")

    async def latest_recovery(self, scene_id: str) -> dict[str, Any] | None:
        return await self.db.fetchone(
            "SELECT * FROM recovery_journal WHERE scene_id = ? ORDER BY saved_at DESC LIMIT 1",
            (scene_id,),
        )
