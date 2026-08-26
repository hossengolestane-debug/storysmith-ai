from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_character_memory_persists(client: AsyncClient, book):
    pid = book["id"]
    created = await client.post(
        f"/api/projects/{pid}/characters",
        json={
            "name": "Leila Farzan",
            "role": "protagonist",
            "identity": "Night-shift archivist at the harbor.",
            "appearance": "Ink-stained fingers, clipped dark hair.",
            "personality": "Precise, privately furious.",
            "psychology": "Keeps grief in labeled boxes.",
            "story_goal": "Prove the ledger is a murder list, not a clerical error.",
            "motivation": "Her brother is named on page one.",
            "conflict": "The port authority wants the ledger burned.",
            "secret": "She already copied the ledger.",
            "arc_beginning": "Obedient clerk",
            "arc_middle": "Thief of records",
            "arc_final": "Witness who will not recant",
            "voice_speech_length": 3,
            "voice_humor": 2,
            "voice_sarcasm": 7,
            "voice_formality": 6,
            "voice_aggression": 3,
            "voice_emotional_openness": 2,
            "favorite_expressions": "as recorded",
            "forbidden_expressions": "to be honest",
            "locked": True,
        },
    )
    assert created.status_code == 200, created.text
    cid = created.json()["id"]

    listed = await client.get(f"/api/projects/{pid}/characters")
    assert listed.status_code == 200
    names = [c["name"] for c in listed.json()]
    assert "Leila Farzan" in names

    fetched = next(c for c in listed.json() if c["id"] == cid)
    assert fetched["secret"] == "She already copied the ledger."
    assert fetched["voice_sarcasm"] == 7
    assert fetched["locked"] == 1
    assert fetched["forbidden_expressions"] == "to be honest"

    updated = await client.put(
        f"/api/projects/{pid}/characters/{cid}",
        json={"knowledge_notes": "Does not know the deputy signed the ledger."},
    )
    assert updated.status_code == 200
    assert "deputy" in updated.json()["knowledge_notes"]
