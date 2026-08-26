---
id: extraction
version: 1
role: summarization
---
{{system_rules}}

Extract structured story memory from the accepted chapter. Return JSON only with this shape:
{
  "events": [{"summary": "", "story_day": null, "location": null, "characters": []}],
  "new_facts": [{"subject": "", "fact": "", "importance": 5, "permanent": false}],
  "character_changes": [{"character": "", "field": "", "before": null, "after": "", "justification": ""}],
  "relationship_changes": [{"from_character": "", "to_character": "", "trust_delta": 0, "attraction_delta": 0, "conflict_delta": 0, "respect_delta": 0, "fear_delta": 0, "intimacy_delta": 0, "note": ""}],
  "objects": [{"name": "", "location": null, "owner": null, "status": null, "note": ""}],
  "secrets": [{"title": "", "content": "", "known_by": [], "revealed": false}],
  "locations": [{"name": "", "description": ""}],
  "unresolved_questions": [{"question": "", "importance": 5}],
  "foreshadowing": [{"description": "", "planted": true}],
  "scene_summary": "",
  "chapter_summary": ""
}

Do not include private author notes. Do not invent facts that are not in the text.
Locked character fields must not be overwritten — list them as changes only if the prose clearly establishes them.

# Story Bible
{{story_bible}}

# Chapter text
{{current_request}}
