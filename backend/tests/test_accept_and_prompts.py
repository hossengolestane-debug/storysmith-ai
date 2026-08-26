from __future__ import annotations

import pytest
from httpx import AsyncClient

from storysmith.services.prompts import library


def test_prompt_templates_load():
    ids = {t["id"] for t in library.list()}
    for required in {"writing", "planning", "editing", "continuity", "extraction", "idea_propose"}:
        assert required in ids
    body = library.get("writing").render(
        system_rules="RULES",
        book_style="en",
        story_bible="bible",
        scene_goal="goal",
        character_context="chars",
        retrieved_memory="mem",
        writing_rules="no slop",
        current_request="write",
    )
    assert "RULES" in body
    assert "write" in body


@pytest.mark.asyncio
async def test_accept_extracts_memory_without_ollama(client: AsyncClient, book):
    pid = book["id"]
    tree = (await client.get(f"/api/projects/{pid}/tree")).json()
    scene_id = tree["scenes"][0]["id"]
    text = "<p>Leila hid the brass key under the blotter and decided Kaveh could be trusted with the night watch.</p>"
    await client.put(f"/api/projects/{pid}/scenes/{scene_id}", json={"content": text})
    leila = (await client.post(f"/api/projects/{pid}/characters", json={"name": "Leila"})).json()
    kaveh = (await client.post(f"/api/projects/{pid}/characters", json={"name": "Kaveh"})).json()
    await client.post(
        f"/api/projects/{pid}/relationships",
        json={"from_character_id": leila["id"], "to_character_id": kaveh["id"], "trust": 20},
    )
    res = await client.post(
        f"/api/projects/{pid}/accept",
        json={"scene_id": scene_id, "text": text},
    )
    assert res.status_code == 200, res.text
    job_id = res.json()["extract_job_id"]
    # drain the extract job (no model — heuristic JSON)
    for _ in range(40):
        job = (await client.get(f"/api/jobs/{job_id}")).json()
        if job["status"] in {"completed", "failed", "canceled"}:
            break
        import asyncio

        await asyncio.sleep(0.05)
    assert job["status"] in {"completed", "failed"}
    ctx = (await client.get(f"/api/projects/{pid}/context", params={"scene_id": scene_id})).json()
    assert ctx["private_notes_excluded"] is True
    assert ctx["tokens_used"] > 0
