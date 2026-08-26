"""Async SQLite helpers for the catalog and per-novel project databases."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable

import aiosqlite

from storysmith.db.migrate import apply_migrations


def _row_factory(cursor: aiosqlite.Cursor, row: tuple[Any, ...]) -> dict[str, Any]:
    return {col[0]: row[i] for i, col in enumerate(cursor.description)}


async def connect(path: Path, *, schema: str) -> aiosqlite.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    db = await aiosqlite.connect(path)
    db.row_factory = _row_factory
    await db.execute("PRAGMA foreign_keys = ON")
    await db.execute("PRAGMA journal_mode = WAL")
    await db.execute("PRAGMA busy_timeout = 5000")
    await apply_migrations(db, schema)
    await db.commit()
    return db


class Database:
    def __init__(self, conn: aiosqlite.Connection):
        self.conn = conn

    async def execute(self, sql: str, params: Iterable[Any] = ()) -> aiosqlite.Cursor:
        cur = await self.conn.execute(sql, tuple(params))
        await self.conn.commit()
        return cur

    async def executescript(self, sql: str) -> None:
        await self.conn.executescript(sql)
        await self.conn.commit()

    async def fetchone(self, sql: str, params: Iterable[Any] = ()) -> dict[str, Any] | None:
        cur = await self.conn.execute(sql, tuple(params))
        return await cur.fetchone()

    async def fetchall(self, sql: str, params: Iterable[Any] = ()) -> list[dict[str, Any]]:
        cur = await self.conn.execute(sql, tuple(params))
        rows = await cur.fetchall()
        return list(rows)

    async def close(self) -> None:
        await self.conn.close()


class CatalogDB(Database):
    schema = "catalog"


class ProjectDB(Database):
    schema = "project"

    @staticmethod
    def dumps(value: Any) -> str:
        return json.dumps(value, ensure_ascii=False)

    @staticmethod
    def loads(value: Any, default: Any = None) -> Any:
        if value is None or value == "":
            return default
        if isinstance(value, (dict, list)):
            return value
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return default
