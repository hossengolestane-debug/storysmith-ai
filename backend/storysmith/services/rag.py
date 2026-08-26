"""Local vector / lexical retrieval. No external server."""

from __future__ import annotations

import hashlib
import math
import re
import struct
from typing import Iterable

import numpy as np

from storysmith.db.engine import ProjectDB
from storysmith.util import new_id


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[\w\u0600-\u06FF]{2,}", (text or "").lower())


def lexical_score(query: str, document: str) -> float:
    q = set(_tokenize(query))
    d = _tokenize(document)
    if not q or not d:
        return 0.0
    overlap = sum(1 for t in d if t in q)
    return overlap / math.sqrt(len(d))


def hash_embed(text: str, dims: int = 256) -> list[float]:
    """Deterministic fallback embedding when no Ollama embedding model is assigned."""
    vec = np.zeros(dims, dtype=np.float32)
    for token in _tokenize(text):
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        idx = int.from_bytes(digest[:4], "little") % dims
        sign = 1.0 if digest[4] % 2 == 0 else -1.0
        vec[idx] += sign
    norm = np.linalg.norm(vec)
    if norm:
        vec = vec / norm
    return vec.tolist()


def pack_vector(values: list[float]) -> bytes:
    return struct.pack(f"{len(values)}f", *values)


def unpack_vector(blob: bytes | None) -> list[float]:
    if not blob:
        return []
    n = len(blob) // 4
    return list(struct.unpack(f"{n}f", blob))


def cosine(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    va = np.asarray(a, dtype=np.float32)
    vb = np.asarray(b, dtype=np.float32)
    denom = float(np.linalg.norm(va) * np.linalg.norm(vb))
    if denom == 0:
        return 0.0
    return float(np.dot(va, vb) / denom)


class LocalVectorStore:
    def __init__(self, db: ProjectDB):
        self.db = db

    async def upsert_chunk(
        self,
        *,
        memory_id: str | None,
        chunk_text: str,
        vector: list[float] | None,
        model: str,
    ) -> str:
        eid = new_id()
        blob = pack_vector(vector) if vector else None
        await self.db.execute(
            """
            INSERT INTO embeddings (id, memory_id, chunk_text, vector, dims, model)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (eid, memory_id, chunk_text, blob, len(vector or []), model),
        )
        return eid

    async def search(self, query: str, query_vec: list[float] | None, limit: int = 8) -> list[dict]:
        rows = await self.db.fetchall("SELECT * FROM embeddings")
        scored: list[tuple[float, dict]] = []
        for row in rows:
            vec = unpack_vector(row.get("vector"))
            semantic = cosine(query_vec, vec) if query_vec and vec else 0.0
            lexical = lexical_score(query, row.get("chunk_text") or "")
            score = (0.7 * semantic + 0.3 * lexical) if query_vec else lexical
            scored.append((score, row))
        scored.sort(key=lambda x: x[0], reverse=True)
        out = []
        for score, row in scored[:limit]:
            if score <= 0:
                continue
            item = dict(row)
            item["score"] = round(score, 4)
            item.pop("vector", None)
            out.append(item)
        return out


def chunk_text(text: str, size: int = 700, overlap: int = 80) -> Iterable[str]:
    words = (text or "").split()
    if not words:
        return []
    chunks = []
    i = 0
    while i < len(words):
        piece = " ".join(words[i : i + size])
        if piece.strip():
            chunks.append(piece)
        i += max(1, size - overlap)
    return chunks
