"""Local data-directory helpers. Manuscripts never leave the machine."""

from __future__ import annotations

import os
import sys
from pathlib import Path


APP_NAME = "StorySmith"


def home_dir() -> Path:
    override = os.environ.get("STORYSMITH_HOME")
    if override:
        path = Path(override).expanduser()
        path.mkdir(parents=True, exist_ok=True)
        return path
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
        path = base / APP_NAME
    elif sys.platform == "darwin":
        path = Path.home() / "Library" / "Application Support" / APP_NAME
    else:
        path = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "storysmith"
    path.mkdir(parents=True, exist_ok=True)
    return path


def catalog_db_path() -> Path:
    return home_dir() / "catalog.db"


def library_dir() -> Path:
    path = home_dir() / "library"
    path.mkdir(parents=True, exist_ok=True)
    return path


def backups_dir() -> Path:
    path = home_dir() / "backups"
    path.mkdir(parents=True, exist_ok=True)
    return path


def logs_dir() -> Path:
    path = home_dir() / "logs"
    path.mkdir(parents=True, exist_ok=True)
    return path


def prompts_override_dir() -> Path:
    path = home_dir() / "prompts"
    path.mkdir(parents=True, exist_ok=True)
    return path


def recovery_dir() -> Path:
    path = home_dir() / "recovery"
    path.mkdir(parents=True, exist_ok=True)
    return path


def project_dir(slug: str) -> Path:
    path = library_dir() / slug
    path.mkdir(parents=True, exist_ok=True)
    return path


def project_db_path(slug: str) -> Path:
    return project_dir(slug) / "project.db"
