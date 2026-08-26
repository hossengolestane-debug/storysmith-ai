"""Rule-based Phase 1 continuity checker. Never mutates user text."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Iterable


@dataclass
class ContinuityIssue:
    severity: str
    category: str
    message: str
    evidence: str = ""
    details: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "severity": self.severity,
            "category": self.category,
            "message": self.message,
            "evidence": self.evidence,
            "details": self.details,
        }


def _plain(text: str | None) -> str:
    if not text:
        return ""
    return re.sub(r"<[^>]+>", " ", text).lower()


def _contains_any(haystack: str, needles: Iterable[str]) -> str | None:
    for needle in needles:
        n = (needle or "").strip()
        if len(n) < 3:
            continue
        if n.lower() in haystack:
            return n
    return None


def check_knowledge_boundary(
    *,
    scene_text: str,
    pov_character: dict[str, Any] | None,
    secrets: list[dict[str, Any]],
) -> list[ContinuityIssue]:
    issues: list[ContinuityIssue] = []
    text = _plain(scene_text)
    pov_id = (pov_character or {}).get("id")
    pov_name = (pov_character or {}).get("name") or "POV character"
    for secret in secrets:
        if secret.get("revealed"):
            continue
        known = secret.get("known_by") or []
        if isinstance(known, str):
            import json

            try:
                known = json.loads(known)
            except json.JSONDecodeError:
                known = [s.strip() for s in known.split(",") if s.strip()]
        if pov_id and pov_id in known:
            continue
        if pov_name and pov_name in known:
            continue
        needles = [secret.get("title") or "", secret.get("content") or ""]
        hit = _contains_any(text, needles)
        if hit:
            issues.append(
                ContinuityIssue(
                    severity="error",
                    category="knowledge",
                    message=(
                        f"{pov_name} appears to know unrevealed secret "
                        f"“{secret.get('title') or 'untitled'}”."
                    ),
                    evidence=hit,
                    details={"secret_id": secret.get("id"), "character_id": pov_id},
                )
            )
    return issues


def check_object_locations(
    *,
    objects: list[dict[str, Any]],
    claimed_locations: dict[str, list[str]] | None = None,
    scene_location_name: str | None = None,
    scene_text: str = "",
) -> list[ContinuityIssue]:
    """Flag an object claimed in two places, or present in a scene without transfer."""
    issues: list[ContinuityIssue] = []
    claimed_locations = claimed_locations or {}
    text = _plain(scene_text)
    for obj in objects:
        name = obj.get("name") or ""
        loc = obj.get("current_location") or obj.get("location")
        claims = list(claimed_locations.get(obj.get("id") or name, []))
        if loc:
            claims.append(str(loc))
        unique = {c for c in claims if c}
        if len(unique) > 1:
            issues.append(
                ContinuityIssue(
                    severity="error",
                    category="object",
                    message=f"Object “{name}” cannot exist in two places without a transfer: {', '.join(sorted(unique))}.",
                    details={"object_id": obj.get("id"), "locations": sorted(unique)},
                )
            )
        if (
            scene_location_name
            and loc
            and name
            and name.lower() in text
            and scene_location_name.lower() != str(loc).lower()
            and "gave" not in text
            and "handed" not in text
            and "left" not in text
        ):
            issues.append(
                ContinuityIssue(
                    severity="warning",
                    category="object",
                    message=(
                        f"Object “{name}” is recorded at {loc} but appears in a scene at {scene_location_name} "
                        "with no transfer noted."
                    ),
                    details={"object_id": obj.get("id")},
                )
            )
    return issues


def check_dead_characters(
    *,
    characters: list[dict[str, Any]],
    scene_text: str,
    scene_involved_ids: list[str] | None = None,
) -> list[ContinuityIssue]:
    issues: list[ContinuityIssue] = []
    text = _plain(scene_text)
    involved = set(scene_involved_ids or [])
    for ch in characters:
        if (ch.get("status") or "alive").lower() != "dead":
            continue
        name = ch.get("name") or ""
        appears = (ch.get("id") in involved) or (name and name.lower() in text)
        if not appears:
            continue
        justification = ("flashback" in text) or ("ghost" in text) or ("memory" in text) or ("dream" in text)
        if not justification:
            issues.append(
                ContinuityIssue(
                    severity="error",
                    category="character",
                    message=f"Dead character “{name}” appears alive without justification (flashback, memory, or supernatural frame).",
                    details={"character_id": ch.get("id")},
                )
            )
    return issues


def check_location_teleport(
    *,
    character_name: str,
    previous_location: str | None,
    current_location: str | None,
    travel_mentioned: bool,
    has_timeline: bool,
) -> list[ContinuityIssue]:
    issues: list[ContinuityIssue] = []
    if not has_timeline or not previous_location or not current_location:
        return issues
    if previous_location.lower() == current_location.lower():
        return issues
    if not travel_mentioned:
        issues.append(
            ContinuityIssue(
                severity="warning",
                category="timeline",
                message=(
                    f"{character_name} was at {previous_location} and is now at {current_location} "
                    "with no travel recorded."
                ),
                details={"from": previous_location, "to": current_location},
            )
        )
    return issues


def check_voice_forbidden(character: dict[str, Any], scene_text: str) -> list[ContinuityIssue]:
    issues: list[ContinuityIssue] = []
    forbidden = character.get("forbidden_expressions") or ""
    phrases = [p.strip() for p in re.split(r"[,;\n]", forbidden) if p.strip()]
    text = _plain(scene_text)
    hit = _contains_any(text, phrases)
    if hit:
        issues.append(
            ContinuityIssue(
                severity="warning",
                category="voice",
                message=f"{character.get('name')} uses a forbidden expression: “{hit}”.",
                evidence=hit,
            )
        )
    return issues


def run_checks(
    *,
    scene_text: str,
    pov_character: dict[str, Any] | None,
    characters: list[dict[str, Any]],
    secrets: list[dict[str, Any]],
    objects: list[dict[str, Any]],
    scene_location_name: str | None = None,
    previous_location: str | None = None,
    travel_mentioned: bool = False,
    has_timeline: bool = False,
    claimed_object_locations: dict[str, list[str]] | None = None,
    involved_ids: list[str] | None = None,
) -> list[ContinuityIssue]:
    issues: list[ContinuityIssue] = []
    issues += check_knowledge_boundary(scene_text=scene_text, pov_character=pov_character, secrets=secrets)
    issues += check_object_locations(
        objects=objects,
        claimed_locations=claimed_object_locations,
        scene_location_name=scene_location_name,
        scene_text=scene_text,
    )
    issues += check_dead_characters(
        characters=characters, scene_text=scene_text, scene_involved_ids=involved_ids
    )
    if pov_character:
        issues += check_voice_forbidden(pov_character, scene_text)
        issues += check_location_teleport(
            character_name=pov_character.get("name") or "Character",
            previous_location=previous_location,
            current_location=scene_location_name,
            travel_mentioned=travel_mentioned,
            has_timeline=has_timeline,
        )
    return issues
