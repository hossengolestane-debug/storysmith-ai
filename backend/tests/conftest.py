from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

# Isolate all StorySmith data before app imports resolve paths.
os.environ["STORYSMITH_HOME"] = str(Path(tempfile.mkdtemp(prefix="storysmith-test-")))

from storysmith.main import app  # noqa: E402
from storysmith.services.jobs import queue  # noqa: E402
from storysmith.services.store import store  # noqa: E402
from storysmith.state import app_state  # noqa: E402


@pytest_asyncio.fixture
async def client():
    await store.start()
    queue.set_handler(app_state.generation.handle)
    queue.start()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    await queue.stop()
    await store.close()


@pytest_asyncio.fixture
async def book(client: AsyncClient):
    res = await client.post(
        "/api/projects",
        json={
            "title": "The Glass Harbor",
            "working_title": "Harbor",
            "language": "en",
            "genre": "mystery",
            "secondary_genres": ["drama"],
            "target_word_count": 80000,
            "target_chapters": 24,
            "avg_chapter_length": 3300,
            "pov": "third-limited",
            "tense": "past",
            "narrative_voice": "literary",
            "intensity": {"mystery": 8, "drama": 6, "romance": 2},
            "core_idea": "A harbor archivist finds a ledger that names the living as already dead.",
        },
    )
    assert res.status_code == 200, res.text
    return res.json()
