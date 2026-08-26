from __future__ import annotations

import pytest
from httpx import AsyncClient

from storysmith.schemas.memory import ExtractedMemory, RelationshipChange
from storysmith.services.memory import MemoryService
from storysmith.services.store import store


@pytest.mark.asyncio
async def test_relationship_updates_after_accepted_chapter(client: AsyncClient, book):
    pid = book["id"]
    a = (await client.post(f"/api/projects/{pid}/characters", json={"name": "Leila", "role": "protagonist"})).json()
    b = (await client.post(f"/api/projects/{pid}/characters", json={"name": "Kaveh", "role": "ally"})).json()
    rel = (
        await client.post(
            f"/api/projects/{pid}/relationships",
            json={
                "from_character_id": a["id"],
                "to_character_id": b["id"],
                "trust": 40,
                "attraction": 10,
                "conflict": 20,
            },
        )
    ).json()
    assert rel["trust"] == 40

    pdb = await store.open_project(pid)
    mem = MemoryService(pdb)
    extracted = ExtractedMemory(
        relationship_changes=[
            RelationshipChange(
                from_character="Leila",
                to_character="Kaveh",
                trust_delta=15,
                conflict_delta=-5,
                note="He kept the watch with her.",
            )
        ],
        chapter_summary="They wait out the raid together.",
    )
    tree = (await client.get(f"/api/projects/{pid}/tree")).json()
    chapter_id = tree["chapters"][0]["id"]
    scene_id = tree["scenes"][0]["id"]
    applied = await mem.apply_extracted(
        extracted,
        chapter_id=chapter_id,
        scene_id=scene_id,
        locked_bible_fields=[],
        locked_character_ids=set(),
        name_to_character={"leila": a, "kaveh": b},
        name_to_relationship={("leila", "kaveh"): rel},
    )
    assert applied["relationships"] == 1

    rows = (await client.get(f"/api/projects/{pid}/relationships")).json()
    updated = next(r for r in rows if r["id"] == rel["id"])
    assert updated["trust"] == 55
    assert updated["conflict"] == 15


@pytest.mark.asyncio
async def test_locked_relationship_not_auto_changed(client: AsyncClient, book):
    pid = book["id"]
    a = (await client.post(f"/api/projects/{pid}/characters", json={"name": "Leila"})).json()
    b = (await client.post(f"/api/projects/{pid}/characters", json={"name": "Deputy"})).json()
    rel = (
        await client.post(
            f"/api/projects/{pid}/relationships",
            json={"from_character_id": a["id"], "to_character_id": b["id"], "trust": 5, "locked": 1},
        )
    ).json()
    pdb = await store.open_project(pid)
    applied = await MemoryService(pdb).apply_extracted(
        ExtractedMemory(
            relationship_changes=[
                RelationshipChange(from_character="Leila", to_character="Deputy", trust_delta=50)
            ]
        ),
        chapter_id=None,
        scene_id=None,
        locked_bible_fields=[],
        locked_character_ids=set(),
        name_to_character={"leila": a, "deputy": b},
        name_to_relationship={("leila", "deputy"): rel},
    )
    assert applied["relationships"] == 0
    rows = (await client.get(f"/api/projects/{pid}/relationships")).json()
    assert next(r for r in rows if r["id"] == rel["id"])["trust"] == 5
