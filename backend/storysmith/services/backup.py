"""Local backups and .storysmith zip archives with integrity checks."""

from __future__ import annotations

import hashlib
import json
import shutil
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from storysmith.paths import backups_dir, project_dir
from storysmith.util import new_id, utcnow

MANIFEST = "manifest.json"
ARCHIVE_VERSION = 1


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _file_checksums(root: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        if rel == MANIFEST:
            continue
        out[rel] = _sha256(path)
    return out


def create_folder_backup(slug: str, kind: str = "auto") -> dict[str, Any]:
    src = project_dir(slug)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    dest = backups_dir() / slug / f"{kind}-{stamp}"
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns("*.tmp"))
    checksums = _file_checksums(dest)
    manifest = {
        "version": ARCHIVE_VERSION,
        "kind": kind,
        "slug": slug,
        "created_at": utcnow(),
        "checksums": checksums,
    }
    (dest / MANIFEST).write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return {"id": new_id(), "path": str(dest), "kind": kind, "checksum": checksums.get("project.db"), "manifest": manifest}


def create_archive(slug: str, dest_path: Path | None = None) -> dict[str, Any]:
    src = project_dir(slug)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    dest_path = dest_path or (backups_dir() / slug / f"{slug}-{stamp}.storysmith")
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    checksums = _file_checksums(src)
    manifest = {
        "version": ARCHIVE_VERSION,
        "kind": "archive",
        "slug": slug,
        "created_at": utcnow(),
        "checksums": checksums,
        "format": "storysmith-zip",
    }
    with zipfile.ZipFile(dest_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(MANIFEST, json.dumps(manifest, indent=2))
        for rel, _digest in checksums.items():
            zf.write(src / rel, rel)
    return {
        "path": str(dest_path),
        "checksum": _sha256(dest_path),
        "manifest": manifest,
    }


class IntegrityError(Exception):
    pass


def verify_archive(archive_path: Path) -> dict[str, Any]:
    if not zipfile.is_zipfile(archive_path):
        raise IntegrityError("Not a valid .storysmith archive")
    with zipfile.ZipFile(archive_path, "r") as zf:
        names = zf.namelist()
        if MANIFEST not in names:
            raise IntegrityError("Archive missing manifest.json")
        if "project.db" not in names:
            raise IntegrityError("Archive missing project.db")
        manifest = json.loads(zf.read(MANIFEST).decode("utf-8"))
        checksums = manifest.get("checksums") or {}
        for rel, expected in checksums.items():
            if rel not in names:
                raise IntegrityError(f"Missing file: {rel}")
            digest = hashlib.sha256(zf.read(rel)).hexdigest()
            if digest != expected:
                raise IntegrityError(f"Checksum mismatch: {rel}")
    return manifest


def restore_archive(archive_path: Path, dest_slug: str | None = None) -> dict[str, Any]:
    manifest = verify_archive(archive_path)
    slug = dest_slug or manifest.get("slug") or "restored"
    dest = project_dir(slug)
    # Safety: restore into a sibling folder if destination already has a db
    if (dest / "project.db").exists():
        slug = f"{slug}-restored-{new_id()[:6]}"
        dest = project_dir(slug)
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive_path, "r") as zf:
        for info in zf.infolist():
            if info.filename.endswith("/"):
                continue
            target = dest / info.filename
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(zf.read(info.filename))
    return {"slug": slug, "path": str(dest), "manifest": manifest}
