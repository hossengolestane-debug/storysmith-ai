"""Parse and repair malformed model JSON. Used for all internal AI ops."""

from __future__ import annotations

import json
import re
from typing import Any

from pydantic import BaseModel, ValidationError


_FENCE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL | re.IGNORECASE)


def extract_json_text(raw: str) -> str:
    if not raw:
        return ""
    text = raw.strip()
    fenced = _FENCE.search(text)
    if fenced:
        text = fenced.group(1).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        text = text[start : end + 1]
    else:
        start = text.find("[")
        end = text.rfind("]")
        if start != -1 and end != -1 and end > start:
            text = text[start : end + 1]
    return text


def _strip_trailing_commas(text: str) -> str:
    return re.sub(r",(\s*[}\]])", r"\1", text)


def _fix_single_quotes(text: str) -> str:
    # Only when it looks like JS-style keys/strings, not apostrophes in prose.
    if '"' not in text and "'" in text:
        return text.replace("'", '"')
    return text


def loads_repaired(raw: str) -> Any:
    text = extract_json_text(raw)
    if not text:
        raise ValueError("No JSON object found")
    attempts = [
        text,
        _strip_trailing_commas(text),
        _fix_single_quotes(_strip_trailing_commas(text)),
        _strip_trailing_commas(_fix_single_quotes(text)).replace("\n", " "),
    ]
    last: Exception | None = None
    for attempt in attempts:
        try:
            return json.loads(attempt)
        except json.JSONDecodeError as exc:
            last = exc
    raise ValueError(f"Unable to repair JSON: {last}")


def parse_model(raw: str, model_cls: type[BaseModel]) -> tuple[BaseModel, list[str]]:
    """Validate with Pydantic. Returns (instance, repair_notes)."""
    notes: list[str] = []
    data = loads_repaired(raw)
    try:
        return model_cls.model_validate(data), notes
    except ValidationError as exc:
        notes.append(f"validation_repaired:{exc.error_count()}")
        patched = _default_fill(model_cls, data)
        return model_cls.model_validate(patched), notes


def _default_fill(model_cls: type[BaseModel], data: Any) -> dict[str, Any]:
    if not isinstance(data, dict):
        data = {}
    schema = model_cls.model_json_schema()
    props = schema.get("properties") or {}
    out = dict(data)
    for key, spec in props.items():
        if key in out and out[key] is not None:
            continue
        typ = spec.get("type")
        if typ == "array":
            out[key] = []
        elif typ == "object":
            out[key] = {}
        elif typ == "integer":
            out[key] = spec.get("default", 0)
        elif typ == "number":
            out[key] = spec.get("default", 0)
        elif typ == "boolean":
            out[key] = spec.get("default", False)
        else:
            out[key] = spec.get("default", "")
    return out
