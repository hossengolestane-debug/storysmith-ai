---
id: continuity
version: 1
role: continuity
---
{{system_rules}}

You are checking continuity, not rewriting the book.

# Story Bible rules
{{story_bible}}

# Structured memory
{{retrieved_memory}}

# Character knowledge and voice
{{character_context}}

# Scene / chapter to review
{{current_request}}

Return JSON: {"issues":[{"severity":"warning|error","category":"character|knowledge|object|timeline|location|voice","message":"...","evidence":"..."}]}
Flag contradictions. Do not invent problems. Do not rewrite the prose.
