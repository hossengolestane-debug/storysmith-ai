from __future__ import annotations

from pathlib import Path

import pytest
from httpx import AsyncClient

from storysmith.paths import project_dir
from storysmith.services.backup import IntegrityError, create_archive, restore_archive, verify_archive


@pytest.mark.asyncio
async def test_backup_and_restore_archive(client: AsyncClient, book, tmp_path: Path):
    pid = book["id"]
    tree = (await client.get(f"/api/projects/{pid}/tree")).json()
    scene_id = tree["scenes"][0]["id"]
    await client.put(
        f"/api/projects/{pid}/scenes/{scene_id}",
        json={"content": "The ledger was bound in green cloth."},
    )

    slug = book["slug"]
    archive = create_archive(slug, tmp_path / "harbor.storysmith")
    path = Path(archive["path"])
    assert path.exists()
    manifest = verify_archive(path)
    assert manifest["slug"] == slug
    assert "project.db" in manifest["checksums"]

    # Tamper
    tampered = tmp_path / "bad.storysmith"
    tampered.write_bytes(path.read_bytes()[:-20] + b"XXXXXXXXXXXXXXXXXXXX")
    with pytest.raises(IntegrityError):
        verify_archive(tampered)

    restored = restore_archive(path, dest_slug="harbor-copy")
    assert Path(restored["path"]).joinpath("project.db").exists()
    # Original still intact
    assert (project_dir(slug) / "project.db").exists()
