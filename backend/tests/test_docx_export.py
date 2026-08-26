from __future__ import annotations

import zipfile
from io import BytesIO

import pytest
from httpx import AsyncClient

from storysmith.services.export import build_docx


def test_docx_smoke_title_and_chapter():
    profile = {"title": "The Glass Harbor", "working_title": "Harbor", "genre": "mystery", "language": "en"}
    chapters = [{"id": "c1", "number": 1, "title": "Chapter 1 — The Ledger"}]
    scenes = {
        "c1": [
            {
                "title": "Opening",
                "content": "<p>The ledger was bound in green cloth.</p><p>Leila did not sit down.</p>",
            }
        ]
    }
    data = build_docx(profile, chapters, scenes)
    assert data[:2] == b"PK"
    with zipfile.ZipFile(BytesIO(data)) as zf:
        names = zf.namelist()
        assert "word/document.xml" in names
        xml = zf.read("word/document.xml").decode("utf-8")
        assert "The Glass Harbor" in xml
        assert "The Ledger" in xml
        assert "green cloth" in xml


def test_docx_persian_rtl_flags():
    profile = {"title": "بندر شیشه‌ای", "language": "fa", "genre": "رمان"}
    chapters = [{"id": "c1", "number": 1, "title": "فصل یک"}]
    scenes = {"c1": [{"content": "<p>دفتر کل با پارچه سبز پوشیده شده بود.</p>"}]}
    data = build_docx(profile, chapters, scenes)
    with zipfile.ZipFile(BytesIO(data)) as zf:
        xml = zf.read("word/document.xml").decode("utf-8")
        assert "بندر" in xml
        assert "w:bidi" in xml or "w:rtl" in xml


@pytest.mark.asyncio
async def test_docx_http_export(client: AsyncClient, book):
    pid = book["id"]
    tree = (await client.get(f"/api/projects/{pid}/tree")).json()
    scene_id = tree["scenes"][0]["id"]
    await client.put(
        f"/api/projects/{pid}/scenes/{scene_id}",
        json={"content": "<p>Rain stitched the harbor into one dark cloth.</p>"},
    )
    res = await client.get(f"/api/projects/{pid}/export/docx")
    assert res.status_code == 200
    assert res.content[:2] == b"PK"
    assert "wordprocessingml" in res.headers.get("content-type", "")
