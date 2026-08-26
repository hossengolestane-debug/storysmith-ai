from __future__ import annotations

from storysmith.services.continuity import check_knowledge_boundary


def test_character_cannot_know_unrevealed_secret():
    secret = {
        "id": "s1",
        "title": "the deputy signed the ledger",
        "content": "the deputy signed the ledger in red ink",
        "revealed": 0,
        "known_by": ["c-leila"],
    }
    pov_stranger = {"id": "c-harbor-master", "name": "Harbor Master"}
    scene = (
        "The Harbor Master smiled and said the deputy signed the ledger in red ink, "
        "as if he had always known."
    )
    issues = check_knowledge_boundary(scene_text=scene, pov_character=pov_stranger, secrets=[secret])
    assert issues
    assert issues[0].category == "knowledge"


def test_knower_is_allowed_to_reference_secret():
    secret = {
        "id": "s1",
        "title": "the deputy signed the ledger",
        "content": "the deputy signed the ledger in red ink",
        "revealed": 0,
        "known_by": ["c-leila"],
    }
    pov = {"id": "c-leila", "name": "Leila"}
    scene = "Leila checked again: the deputy signed the ledger in red ink."
    issues = check_knowledge_boundary(scene_text=scene, pov_character=pov, secrets=[secret])
    assert issues == []


def test_revealed_secret_is_public():
    secret = {
        "id": "s1",
        "title": "the deputy signed the ledger",
        "content": "the deputy signed the ledger",
        "revealed": 1,
        "known_by": [],
    }
    pov = {"id": "c-other", "name": "A sailor"}
    scene = "Everyone on the quay now knew the deputy signed the ledger."
    assert check_knowledge_boundary(scene_text=scene, pov_character=pov, secrets=[secret]) == []
