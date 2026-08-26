"""Assemble retrieved context for generation. Never include private notes or full manuscript."""

from __future__ import annotations

import json
from typing import Any

from storysmith.db.engine import ProjectDB
from storysmith.services.memory import MemoryService
from storysmith.services.persian import is_rtl_language
from storysmith.services.prompts import SYSTEM_RULES, library
from storysmith.util import estimate_tokens


class ContextAssembler:
    def __init__(self, db: ProjectDB):
        self.db = db
        self.memory = MemoryService(db)

    async def profile(self) -> dict[str, Any]:
        row = await self.db.fetchone("SELECT * FROM project_profile LIMIT 1")
        if not row:
            return {}
        row["intensity"] = json.loads(row.get("intensity") or "{}")
        return row

    async def build_for_scene(self, scene_id: str, extra_query: str = "") -> dict[str, Any]:
        scene = await self.db.fetchone("SELECT * FROM scenes WHERE id = ?", (scene_id,))
        if not scene:
            raise KeyError(scene_id)
        chapter = await self.db.fetchone("SELECT * FROM chapters WHERE id = ?", (scene["chapter_id"],))
        bible = await self.db.fetchone("SELECT * FROM story_bibles LIMIT 1")
        profile = await self.profile()
        pov = None
        if scene.get("pov_character_id"):
            pov = await self.db.fetchone("SELECT * FROM characters WHERE id = ?", (scene["pov_character_id"],))
        involved_ids = []
        try:
            involved_ids = json.loads(scene.get("involved_character_ids") or "[]")
        except json.JSONDecodeError:
            involved_ids = []
        if pov:
            involved_ids = list({*involved_ids, pov["id"]})
        characters = []
        for cid in involved_ids:
            ch = await self.db.fetchone("SELECT * FROM characters WHERE id = ?", (cid,))
            if ch:
                characters.append(ch)
        location = None
        if scene.get("location_id"):
            location = await self.db.fetchone("SELECT * FROM locations WHERE id = ?", (scene["location_id"],))
        relationships = []
        if len(involved_ids) >= 2:
            qmarks = ",".join("?" * len(involved_ids))
            relationships = await self.db.fetchall(
                f"""
                SELECT * FROM relationships
                WHERE from_character_id IN ({qmarks}) AND to_character_id IN ({qmarks})
                """,
                (*involved_ids, *involved_ids),
            )
        secrets = await self.db.fetchall("SELECT * FROM secrets")
        threads = await self.db.fetchall("SELECT * FROM plot_threads WHERE status = 'open'")
        rules = await self.db.fetchall("SELECT * FROM writing_rules WHERE enabled = 1")
        forbidden = await self.db.fetchall("SELECT * FROM forbidden_phrases")

        query_parts = [
            scene.get("purpose") or "",
            scene.get("conflict") or "",
            scene.get("title") or "",
            extra_query,
            " ".join(c.get("name") or "" for c in characters),
            (location or {}).get("name") or "",
        ]
        query = " ".join(p for p in query_parts if p)
        retrieved = await self.memory.retrieve(query=query, store="canon", limit=8)

        locked = []
        if bible:
            try:
                locked = json.loads(bible.get("locked_fields") or "[]")
            except json.JSONDecodeError:
                locked = []

        book_style = self._book_style(profile)
        story_bible = self._bible_text(bible, locked)
        scene_goal = self._scene_goal(scene, chapter, location)
        character_context = self._character_text(characters, relationships, secrets)
        retrieved_memory = self._retrieved_text(retrieved, threads, bible)
        writing_rules = self._rules_text(rules, forbidden)

        slots = {
            "system_rules": SYSTEM_RULES,
            "book_style": book_style,
            "story_bible": story_bible,
            "scene_goal": scene_goal,
            "character_context": character_context,
            "retrieved_memory": retrieved_memory,
            "writing_rules": writing_rules,
            "current_request": "",
        }
        token_parts = {k: estimate_tokens(v) for k, v in slots.items()}
        used = sum(token_parts.values())
        return {
            "scene": scene,
            "chapter": chapter,
            "profile": profile,
            "bible": bible,
            "pov": pov,
            "characters": characters,
            "location": location,
            "relationships": relationships,
            "secrets": secrets,
            "threads": threads,
            "retrieved": retrieved,
            "slots": slots,
            "token_parts": token_parts,
            "tokens_used": used,
            "rtl": is_rtl_language((profile or {}).get("language")),
            "private_notes_excluded": True,
        }

    def render(self, template_id: str, slots: dict[str, str], current_request: str) -> str:
        filled = dict(slots)
        filled["current_request"] = current_request
        return library.get(template_id).render(**filled)

    def _book_style(self, profile: dict[str, Any]) -> str:
        intensity = profile.get("intensity") or {}
        lines = [
            f"Language: {profile.get('language') or 'en'}",
            f"Genre: {profile.get('genre') or ''}",
            f"POV: {profile.get('pov') or ''}",
            f"Tense: {profile.get('tense') or ''}",
            f"Narrative voice: {profile.get('narrative_voice') or ''}",
            f"Intensity: {json.dumps(intensity, ensure_ascii=False)}",
        ]
        return "\n".join(lines)

    def _bible_text(self, bible: dict[str, Any] | None, locked: list[str]) -> str:
        if not bible:
            return ""
        keys = [
            "premise",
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
        lines = []
        for key in keys:
            val = bible.get(key)
            if not val:
                continue
            mark = " [LOCKED]" if key in locked else ""
            lines.append(f"{key}{mark}: {val}")
        if locked:
            lines.append("Locked fields must never be changed by the model: " + ", ".join(locked))
        return "\n".join(lines)

    def _scene_goal(self, scene: dict[str, Any], chapter: dict[str, Any] | None, location: dict | None) -> str:
        parts = [
            f"Chapter: {(chapter or {}).get('title')} — purpose: {(chapter or {}).get('purpose') or ''}",
            f"Scene: {scene.get('title')} — function: {scene.get('narrative_function') or scene.get('purpose') or ''}",
            f"Conflict: {scene.get('conflict') or ''}",
            f"Emotion: {scene.get('emotion') or ''}",
            f"Hook: {scene.get('hook') or ''}",
            f"Location: {(location or {}).get('name') or 'unspecified'}",
            f"Target words: {scene.get('target_words') or (chapter or {}).get('target_words') or 'open'}",
        ]
        return "\n".join(parts)

    def _character_text(
        self,
        characters: list[dict[str, Any]],
        relationships: list[dict[str, Any]],
        secrets: list[dict[str, Any]],
    ) -> str:
        blocks = []
        for ch in characters:
            blocks.append(
                f"{ch.get('name')} ({ch.get('role') or 'character'}, {ch.get('status')})\n"
                f"Identity: {ch.get('identity') or ''}\n"
                f"Goal: {ch.get('story_goal') or ''} | Motivation: {ch.get('motivation') or ''}\n"
                f"Conflict: {ch.get('conflict') or ''}\n"
                f"Voice: length={ch.get('voice_speech_length')} humor={ch.get('voice_humor')} "
                f"sarcasm={ch.get('voice_sarcasm')} formality={ch.get('voice_formality')} "
                f"aggression={ch.get('voice_aggression')} openness={ch.get('voice_emotional_openness')}\n"
                f"Favorite: {ch.get('favorite_expressions') or ''} | Forbidden: {ch.get('forbidden_expressions') or ''}"
            )
            # Knowledge boundary: only secrets this character knows
            known = []
            for secret in secrets:
                known_by = []
                try:
                    known_by = json.loads(secret.get("known_by") or "[]")
                except json.JSONDecodeError:
                    pass
                if secret.get("revealed") or ch["id"] in known_by:
                    known.append(secret.get("title"))
            if known:
                blocks.append(f"  Knows: {', '.join(k for k in known if k)}")
            else:
                blocks.append("  Knows: no unrevealed secrets from the bible.")
        for rel in relationships:
            blocks.append(
                f"Relationship {rel.get('from_character_id')} → {rel.get('to_character_id')}: "
                f"trust={rel.get('trust')} attraction={rel.get('attraction')} "
                f"conflict={rel.get('conflict')} intimacy={rel.get('intimacy')}"
            )
        return "\n\n".join(blocks)

    def _retrieved_text(self, retrieved: list[dict[str, Any]], threads: list[dict[str, Any]], bible) -> str:
        lines = []
        for item in retrieved:
            lines.append(f"- ({item.get('memory_type')}, importance {item.get('importance')}) {item.get('chunk') or item.get('content')}")
        if threads:
            lines.append("Open threads:")
            for t in threads:
                lines.append(f"- {t.get('title')}: {t.get('description') or ''}")
        return "\n".join(lines) if lines else "(no prior memory retrieved)"

    def _rules_text(self, rules: list[dict[str, Any]], forbidden: list[dict[str, Any]]) -> str:
        lines = [r.get("rule_text") for r in rules if r.get("rule_text")]
        if forbidden:
            lines.append("Forbidden phrases: " + ", ".join(f.get("phrase") for f in forbidden if f.get("phrase")))
        return "\n".join(lines)
