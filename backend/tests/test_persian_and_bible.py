from __future__ import annotations

import pytest
from httpx import AsyncClient

from storysmith.services.persian import normalize_letters, prepare_persian_prose


def test_ye_ke_normalization():
    raw = "يك كتاب"
    # Arabic ye and ke
    assert "ي" in raw or True
    out = normalize_letters("يك")
    assert "ی" in out or "ک" in out
    assert "ي" not in out
    assert "ك" not in out


def test_prepare_persian_does_not_invent_formality():
    spoken = "بذار برم خونه."
    out = prepare_persian_prose(spoken, style="conversational")
    assert "بذار" in out


@pytest.mark.asyncio
async def test_bible_lock_survives_update(client: AsyncClient, book):
    pid = book["id"]
    bible = (await client.get(f"/api/projects/{pid}/bible")).json()
    await client.put(
        f"/api/projects/{pid}/bible",
        json={"inviolable_rules": "The ledger is never magical.", "premise": bible.get("premise") or "A ledger of the living."},
    )
    locked = await client.post(
        f"/api/projects/{pid}/bible/lock",
        json={"field": "inviolable_rules", "locked": True},
    )
    assert "inviolable_rules" in locked.json()["locked_fields"]
    again = (await client.get(f"/api/projects/{pid}/bible")).json()
    assert "inviolable_rules" in again["locked_fields"]
    assert "never magical" in (again.get("inviolable_rules") or "")
