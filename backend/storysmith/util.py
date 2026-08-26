"""Shared helpers."""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from typing import Any


def new_id() -> str:
    return str(uuid.uuid4())


def utcnow() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def word_count(text: str | None) -> int:
    if not text:
        return 0
    plain = re.sub(r"<[^>]+>", " ", text)
    plain = re.sub(r"&[a-z]+;", " ", plain)
    tokens = re.findall(r"[\w\u0600-\u06FF]+", plain, flags=re.UNICODE)
    return len(tokens)


def estimate_tokens(text: str | None) -> int:
    if not text:
        return 0
    return max(1, int(word_count(text) * 1.35) + len(text) // 8)


def clamp(value: int, lo: int = 0, hi: int = 100) -> int:
    return max(lo, min(hi, int(value)))


def as_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    return str(value).strip().lower() in {"1", "true", "yes", "on"}
