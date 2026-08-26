"""Hierarchical memory: manuscript → scene/chapter summaries → character → global.

Canon and research are separate stores. Private notes are never retrieved.
"""

from __future__ import annotations

import json
from typing import Any

from storysmith.db.engine import ProjectDB
from storysmith.schemas.memory import ExtractedMemory
from storysmith.services.json_repair import parse_model
from storysmith.services.rag import LocalVectorStore, chunk_text, hash_embed
from storysmith.util import clamp, new_id


LOCKED_NEVER_AUTO = {
    "inviolable_rules",
    "premise",
    "ending_direction",
    "name",
    "secret",
}


class MemoryService:
    def __init__(self, db: ProjectDB):
        self.db = db
        self.vectors = LocalVectorStore(db)

    async def add_memory(
        self,
        *,
        memory_type: str,
        content: str,
        structured: dict | None = None,
        importance: int = 5,
        is_permanent: bool = False,
        store: str = "canon",
        source_scene_id: str | None = None,
        source_chapter_id: str | None = None,
        related_character_id: str | None = None,
        related_location_id: str | None = None,
        related_object_id: str | None = None,
        related_secret_id: str | None = None,
        embed_model: str | None = None,
        embedder=None,
    ) -> str:
        if store not in {"canon", "research"}:
            store = "canon"
        mid = new_id()
        await self.db.execute(
            """
            INSERT INTO memories (
                id, memory_type, content, structured_json, importance, is_permanent, store,
                source_scene_id, source_chapter_id, related_character_id, related_location_id,
                related_object_id, related_secret_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                mid,
                memory_type,
                content,
                json.dumps(structured, ensure_ascii=False) if structured else None,
                clamp(importance, 1, 10),
                1 if is_permanent else 0,
                store,
                source_scene_id,
                source_chapter_id,
                related_character_id,
                related_location_id,
                related_object_id,
                related_secret_id,
            ),
        )
        for chunk in chunk_text(content, size=180, overlap=30):
            vector = None
            model_name = embed_model or "hash"
            if embedder and embed_model:
                try:
                    vector = (await embedder([chunk], embed_model))[0]
                except Exception:
                    vector = hash_embed(chunk)
                    model_name = "hash-fallback"
            else:
                vector = hash_embed(chunk)
            await self.vectors.upsert_chunk(
                memory_id=mid, chunk_text=chunk, vector=vector, model=model_name
            )
        return mid

    async def retrieve(
        self,
        *,
        query: str,
        store: str = "canon",
        limit: int = 8,
        query_vec: list[float] | None = None,
    ) -> list[dict[str, Any]]:
        hits = await self.vectors.search(query, query_vec, limit=limit * 2)
        out: list[dict[str, Any]] = []
        for hit in hits:
            mem = None
            if hit.get("memory_id"):
                mem = await self.db.fetchone(
                    "SELECT * FROM memories WHERE id = ? AND store = ?",
                    (hit["memory_id"], store),
                )
            if not mem:
                continue
            item = dict(mem)
            item["score"] = hit.get("score")
            item["chunk"] = hit.get("chunk_text")
            out.append(item)
            if len(out) >= limit:
                break
        return out

    async def apply_extracted(
        self,
        extracted: ExtractedMemory,
        *,
        chapter_id: str | None,
        scene_id: str | None,
        locked_bible_fields: list[str],
        locked_character_ids: set[str],
        name_to_character: dict[str, dict[str, Any]],
        name_to_relationship: dict[tuple[str, str], dict[str, Any]],
    ) -> dict[str, Any]:
        """Persist extracted memory. Locked fields are never auto-changed."""
        applied: dict[str, Any] = {
            "memories": 0,
            "relationships": 0,
            "skipped_locked": [],
        }

        if extracted.chapter_summary:
            await self.add_memory(
                memory_type="chapter_summary",
                content=extracted.chapter_summary,
                importance=8,
                source_chapter_id=chapter_id,
            )
            applied["memories"] += 1
        if extracted.scene_summary:
            await self.add_memory(
                memory_type="scene_summary",
                content=extracted.scene_summary,
                importance=6,
                source_scene_id=scene_id,
                source_chapter_id=chapter_id,
            )
            applied["memories"] += 1

        for fact in extracted.new_facts:
            await self.add_memory(
                memory_type="fact",
                content=f"{fact.subject}: {fact.fact}",
                structured=fact.model_dump(),
                importance=fact.importance,
                is_permanent=fact.permanent,
                source_chapter_id=chapter_id,
                source_scene_id=scene_id,
            )
            applied["memories"] += 1

        for ev in extracted.events:
            await self.add_memory(
                memory_type="event",
                content=ev.summary,
                structured=ev.model_dump(),
                importance=7,
                source_chapter_id=chapter_id,
                source_scene_id=scene_id,
            )
            applied["memories"] += 1

        for q in extracted.unresolved_questions:
            await self.db.execute(
                "INSERT INTO plot_threads (id, title, description, status, importance) VALUES (?, ?, ?, 'open', ?)",
                (new_id(), q.question[:80], q.question, q.importance),
            )

        for seed in extracted.foreshadowing:
            await self.db.execute(
                "INSERT INTO foreshadowing (id, description, planted_scene_id, status) VALUES (?, ?, ?, 'planted')",
                (new_id(), seed.description, scene_id),
            )

        for chg in extracted.character_changes:
            ch = name_to_character.get(chg.character.lower())
            if not ch:
                await self.add_memory(
                    memory_type="character",
                    content=f"{chg.character}: {chg.field} → {chg.after}",
                    structured=chg.model_dump(),
                    importance=6,
                    source_chapter_id=chapter_id,
                )
                applied["memories"] += 1
                continue
            if ch["id"] in locked_character_ids or chg.field in locked_bible_fields:
                applied["skipped_locked"].append(
                    {"character": chg.character, "field": chg.field}
                )
                continue
            if chg.field in LOCKED_NEVER_AUTO:
                applied["skipped_locked"].append(
                    {"character": chg.character, "field": chg.field, "reason": "inviolable"}
                )
                continue
            # Character memory is stored independently of prose; we do not rewrite locked cards.
            await self.add_memory(
                memory_type="character",
                content=f"{chg.character}: {chg.field} → {chg.after}",
                structured=chg.model_dump(),
                importance=6,
                related_character_id=ch["id"],
                source_chapter_id=chapter_id,
            )
            applied["memories"] += 1

        for rel in extracted.relationship_changes:
            key = (rel.from_character.lower(), rel.to_character.lower())
            row = name_to_relationship.get(key)
            if not row:
                # try reverse lookup of names
                a = name_to_character.get(rel.from_character.lower())
                b = name_to_character.get(rel.to_character.lower())
                if a and b:
                    row = await self.db.fetchone(
                        """
                        SELECT * FROM relationships
                        WHERE from_character_id = ? AND to_character_id = ?
                        """,
                        (a["id"], b["id"]),
                    )
            if not row:
                continue
            if row.get("locked"):
                applied["skipped_locked"].append(
                    {"relationship": row["id"], "reason": "locked"}
                )
                continue
            await self.db.execute(
                """
                UPDATE relationships SET
                    trust = MIN(100, MAX(0, trust + ?)),
                    attraction = MIN(100, MAX(0, attraction + ?)),
                    conflict = MIN(100, MAX(0, conflict + ?)),
                    respect = MIN(100, MAX(0, respect + ?)),
                    fear = MIN(100, MAX(0, fear + ?)),
                    intimacy = MIN(100, MAX(0, intimacy + ?)),
                    updated_at = datetime('now')
                WHERE id = ?
                """,
                (
                    rel.trust_delta,
                    rel.attraction_delta,
                    rel.conflict_delta,
                    rel.respect_delta,
                    rel.fear_delta,
                    rel.intimacy_delta,
                    row["id"],
                ),
            )
            await self.db.execute(
                """
                INSERT INTO relationship_events (
                    id, relationship_id, chapter_id, scene_id, summary,
                    trust_delta, attraction_delta, conflict_delta
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    new_id(),
                    row["id"],
                    chapter_id,
                    scene_id,
                    rel.note,
                    rel.trust_delta,
                    rel.attraction_delta,
                    rel.conflict_delta,
                ),
            )
            applied["relationships"] += 1

        for obj in extracted.objects:
            existing = await self.db.fetchone(
                "SELECT * FROM objects WHERE lower(name) = lower(?)", (obj.name,)
            )
            loc = None
            if obj.location:
                loc_row = await self.db.fetchone(
                    "SELECT id FROM locations WHERE lower(name) = lower(?)", (obj.location,)
                )
                loc = loc_row["id"] if loc_row else None
            owner = None
            if obj.owner:
                och = name_to_character.get(obj.owner.lower())
                owner = och["id"] if och else None
            if existing:
                if existing.get("locked"):
                    applied["skipped_locked"].append({"object": obj.name})
                    continue
                await self.db.execute(
                    """
                    UPDATE objects SET description = COALESCE(?, description),
                        current_location_id = COALESCE(?, current_location_id),
                        owner_character_id = COALESCE(?, owner_character_id),
                        status = COALESCE(?, status)
                    WHERE id = ?
                    """,
                    (obj.note or obj.name, loc, owner, obj.status, existing["id"]),
                )
            else:
                await self.db.execute(
                    """
                    INSERT INTO objects (id, name, description, current_location_id, owner_character_id, status)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (new_id(), obj.name, obj.note, loc, owner, obj.status or "present"),
                )
            await self.add_memory(
                memory_type="object",
                content=f"{obj.name} @ {obj.location or 'unknown'} owner={obj.owner or 'n/a'}",
                structured=obj.model_dump(),
                importance=5,
                source_chapter_id=chapter_id,
            )
            applied["memories"] += 1

        for sec in extracted.secrets:
            existing = await self.db.fetchone(
                "SELECT * FROM secrets WHERE lower(title) = lower(?)", (sec.title,)
            )
            known_ids = []
            for name in sec.known_by:
                ch = name_to_character.get(name.lower())
                if ch:
                    known_ids.append(ch["id"])
            payload = json.dumps(known_ids)
            if existing:
                if existing.get("locked"):
                    applied["skipped_locked"].append({"secret": sec.title})
                    continue
                await self.db.execute(
                    "UPDATE secrets SET content = ?, known_by = ?, revealed = ? WHERE id = ?",
                    (sec.content or existing["content"], payload, 1 if sec.revealed else existing["revealed"], existing["id"]),
                )
            else:
                await self.db.execute(
                    """
                    INSERT INTO secrets (id, title, content, revealed, known_by)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (new_id(), sec.title, sec.content, 1 if sec.revealed else 0, payload),
                )

        return applied


def parse_extracted(raw: str) -> tuple[ExtractedMemory, list[str]]:
    model, notes = parse_model(raw, ExtractedMemory)
    assert isinstance(model, ExtractedMemory)
    return model, notes
