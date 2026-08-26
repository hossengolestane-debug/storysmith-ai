from __future__ import annotations

from storysmith.schemas.memory import ExtractedMemory
from storysmith.services.json_repair import loads_repaired, parse_model
from storysmith.services.memory import parse_extracted


def test_repair_fenced_trailing_comma():
    raw = """```json
    {
      "events": [{"summary": "The ledger is opened",}],
      "new_facts": [],
    }
    ```"""
    data = loads_repaired(raw)
    assert data["events"][0]["summary"] == "The ledger is opened"


def test_parse_extracted_fills_missing_fields():
    raw = '{"scene_summary": "A door opens.", "events": [{"summary": "Door"}]}'
    model, notes = parse_extracted(raw)
    assert isinstance(model, ExtractedMemory)
    assert model.scene_summary == "A door opens."
    assert model.relationship_changes == []
    assert model.objects == []
    assert notes == [] or isinstance(notes, list)


def test_parse_model_repairs_validation():
    raw = '{"premise": "A stolen name", "themes": "grief"}'
    # themes should be a list — default fill after validation error
    model, notes = parse_model(raw, ExtractedMemory)
    assert isinstance(model, ExtractedMemory)
    assert model.events == []
