"""Versioned, file-based prompt templates. Override without rewriting app code."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from storysmith.paths import prompts_override_dir

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "prompts" / "templates"
SLOT = re.compile(r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}")


@dataclass
class PromptTemplate:
    id: str
    version: int
    role: str
    body: str
    path: Path

    def render(self, **slots: str) -> str:
        def repl(match: re.Match[str]) -> str:
            key = match.group(1)
            return slots.get(key, "")

        return SLOT.sub(repl, self.body)


def _parse_frontmatter(raw: str, path: Path) -> PromptTemplate:
    meta: dict[str, str] = {}
    body = raw
    if raw.startswith("---"):
        parts = raw.split("---", 2)
        if len(parts) >= 3:
            for line in parts[1].splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip()
            body = parts[2].strip()
    return PromptTemplate(
        id=meta.get("id", path.stem),
        version=int(meta.get("version", "1")),
        role=meta.get("role", path.stem),
        body=body,
        path=path,
    )


class PromptLibrary:
    def __init__(self) -> None:
        self._cache: dict[str, PromptTemplate] = {}
        self.reload()

    def reload(self) -> None:
        self._cache.clear()
        for folder in (TEMPLATES_DIR, prompts_override_dir()):
            if not folder.exists():
                continue
            for path in folder.glob("*.md"):
                tmpl = _parse_frontmatter(path.read_text(encoding="utf-8"), path)
                self._cache[tmpl.id] = tmpl

    def get(self, template_id: str) -> PromptTemplate:
        if template_id not in self._cache:
            raise KeyError(f"Unknown prompt template: {template_id}")
        return self._cache[template_id]

    def list(self) -> list[dict[str, str | int]]:
        return [
            {"id": t.id, "version": t.version, "role": t.role, "path": str(t.path)}
            for t in self._cache.values()
        ]

    def save_override(self, template_id: str, body: str) -> PromptTemplate:
        existing = self.get(template_id)
        dest = prompts_override_dir() / f"{template_id}.md"
        dest.write_text(
            f"---\nid: {existing.id}\nversion: {existing.version}\nrole: {existing.role}\n---\n\n{body}\n",
            encoding="utf-8",
        )
        self.reload()
        return self.get(template_id)


library = PromptLibrary()


SYSTEM_RULES = """You are StorySmith, a local novel-studio writing partner.
The author is the final authority. Never change locked facts.
Do not impersonate living or copyrighted authors. Do not copy existing books.
Every scene must have a narrative function: purpose, change, conflict, outcome, momentum.
Avoid generic AI slop: repetitive metaphors, purple prose, identical hooks, and characters restating facts the reader already knows.
Do not auto-formalize conversational dialogue.
Do not dump worldbuilding. Reveal only what this scene needs.
If the language is Persian, respect RTL punctuation, nim-fasele, and the author's chosen style (formal / conversational / mixed).
Never send or request content outside this local machine.
"""
