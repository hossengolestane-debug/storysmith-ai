"""Versioned SQL migrations applied in order. Safe to re-run."""

from __future__ import annotations

from pathlib import Path

import aiosqlite

MIGRATIONS_DIR = Path(__file__).parent / "migrations"


def _available(schema: str) -> list[tuple[int, str, Path]]:
    prefix = f"{schema}_"
    found: list[tuple[int, str, Path]] = []
    if not MIGRATIONS_DIR.exists():
        return found
    for path in sorted(MIGRATIONS_DIR.glob(f"{prefix}*.sql")):
        stem = path.stem  # catalog_001_initial
        parts = stem.split("_", 2)
        if len(parts) < 3:
            continue
        version = int(parts[1])
        name = parts[2]
        found.append((version, name, path))
    return found


async def apply_migrations(conn: aiosqlite.Connection, schema: str) -> list[int]:
    await conn.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            applied_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
        """
    )
    cur = await conn.execute("SELECT version FROM schema_migrations")
    applied = {row[0] if not isinstance(row, dict) else row["version"] for row in await cur.fetchall()}
    newly: list[int] = []
    for version, name, path in _available(schema):
        if version in applied:
            continue
        sql = path.read_text(encoding="utf-8")
        await conn.executescript(sql)
        await conn.execute(
            "INSERT INTO schema_migrations (version, name) VALUES (?, ?)",
            (version, name),
        )
        newly.append(version)
    await conn.commit()
    return newly


async def current_version(conn: aiosqlite.Connection) -> int:
    cur = await conn.execute("SELECT COALESCE(MAX(version), 0) AS v FROM schema_migrations")
    row = await cur.fetchone()
    if row is None:
        return 0
    if isinstance(row, dict):
        return int(row["v"] or 0)
    return int(row[0] or 0)
