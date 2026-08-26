from __future__ import annotations

from storysmith.services.continuity import (
    check_dead_characters,
    check_location_teleport,
    check_object_locations,
    run_checks,
)


def test_object_cannot_exist_in_two_places_without_transfer():
    obj = {"id": "o1", "name": "brass key", "current_location": "Leila's desk"}
    issues = check_object_locations(
        objects=[obj],
        claimed_locations={"o1": ["Evidence locker"]},
    )
    assert any(i.category == "object" for i in issues)
    assert "two places" in issues[0].message


def test_object_single_location_is_fine():
    obj = {"id": "o1", "name": "brass key", "current_location": "Leila's desk"}
    assert check_object_locations(objects=[obj], claimed_locations={"o1": ["Leila's desk"]}) == []


def test_dead_character_cannot_appear_alive_without_justification():
    characters = [{"id": "c1", "name": "Navid", "status": "dead"}]
    scene = "Navid poured tea and asked about the weather."
    issues = check_dead_characters(characters=characters, scene_text=scene, scene_involved_ids=["c1"])
    assert issues
    assert issues[0].category == "character"


def test_dead_character_allowed_in_memory():
    characters = [{"id": "c1", "name": "Navid", "status": "dead"}]
    scene = "In memory, Navid poured tea the night before the storm."
    issues = check_dead_characters(characters=characters, scene_text=scene, scene_involved_ids=["c1"])
    assert issues == []


def test_timeline_teleport_flagged_when_data_exists():
    issues = check_location_teleport(
        character_name="Leila",
        previous_location="Harbor archive",
        current_location="Mountain shrine",
        travel_mentioned=False,
        has_timeline=True,
    )
    assert issues
    assert issues[0].category == "timeline"


def test_run_checks_bundle():
    issues = run_checks(
        scene_text="Navid laughed and mentioned the deputy signed the ledger in red ink.",
        pov_character={"id": "c-navid", "name": "Navid", "status": "dead", "forbidden_expressions": ""},
        characters=[{"id": "c-navid", "name": "Navid", "status": "dead"}],
        secrets=[
            {
                "id": "s1",
                "title": "the deputy signed the ledger",
                "content": "the deputy signed the ledger in red ink",
                "revealed": 0,
                "known_by": [],
            }
        ],
        objects=[{"id": "o1", "name": "ledger", "current_location": "safe"}],
        involved_ids=["c-navid"],
    )
    cats = {i.category for i in issues}
    assert "knowledge" in cats
    assert "character" in cats
