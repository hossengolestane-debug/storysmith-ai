"""Generation pipeline: retrieve → prompt → stream → continuity → review."""

from __future__ import annotations

import json
import logging
from typing import Any

from storysmith.ai.provider import GenerateRequest, LLMProvider
from storysmith.schemas.memory import ExtractedMemory, IdeaProposal
from storysmith.services.continuity import run_checks
from storysmith.services.context import ContextAssembler
from storysmith.services.jobs import JobRecord, queue
from storysmith.services.json_repair import parse_model
from storysmith.services.manuscript import ManuscriptService
from storysmith.services.memory import MemoryService, parse_extracted
from storysmith.services.persian import prepare_persian_prose
from storysmith.services.prompts import SYSTEM_RULES, library
from storysmith.services.store import store
from storysmith.util import estimate_tokens, new_id

log = logging.getLogger("storysmith")

REWRITE_INSTRUCTIONS = {
    "rewrite": "Rewrite this passage with sharper prose. Keep meaning and facts.",
    "more_emotional": "Increase emotional intensity without melodrama or purple prose.",
    "less_emotional": "Reduce emotional intensity. Keep the facts and subtext.",
    "more_natural": "Make this sound more natural and spoken, especially dialogue.",
    "tension": "Increase tension and stakes. Do not add new plot facts.",
    "dialogue": "Improve the dialogue so each speaker has a distinct voice.",
    "description": "Strengthen sensory description. Avoid cliché metaphor.",
    "shorten": "Shorten this passage. Keep essential beats.",
    "expand": "Expand this passage with concrete action and subtext, not filler.",
    "conversational": "Make this more conversational. Do not formalize speech.",
}


class GenerationService:
    def __init__(self, provider: LLMProvider):
        self.provider = provider

    async def handle(self, job: JobRecord) -> None:
        assignments = await store.model_assignments()
        role = {
            "generate_chapter": "writing",
            "generate_scene": "writing",
            "continue_scene": "writing",
            "rewrite_chapter": "editing",
            "rewrite_selection": "editing",
            "propose_idea": "planning",
            "extract_memory": "summarization",
            "continuity": "continuity",
        }.get(job.job_type, "writing")
        model = job.model_name or assignments.get(role) or assignments.get("writing")
        if not model and job.job_type != "continuity_rules_only":
            health = await self.provider.health()
            models = health.get("models") or []
            model = models[0] if models else None
        job.model_name = model

        if job.job_type == "propose_idea":
            await self._propose_idea(job, model)
            return
        if job.job_type == "rewrite_selection":
            await self._rewrite_selection(job, model)
            return
        if job.job_type == "extract_memory":
            await self._extract(job, model)
            return
        await self._write(job, model, role)

    async def _write(self, job: JobRecord, model: str | None, role: str) -> None:
        pdb = await store.open_project(job.project_id)
        queue.attach_db(job.project_id, pdb)
        ctx = ContextAssembler(pdb)
        scene_id = job.payload.get("scene_id")
        if not scene_id:
            raise RuntimeError("scene_id is required")
        bundle = await ctx.build_for_scene(scene_id, extra_query=job.payload.get("instruction") or "")
        request_text = self._request_text(job, bundle)
        template_id = "editing" if role == "editing" else "writing"
        prompt = ctx.render(template_id, bundle["slots"], request_text)
        job.context_tokens = estimate_tokens(prompt)
        job.result["context"] = {
            "tokens_used": job.context_tokens,
            "parts": bundle["token_parts"],
            "retrieved": [
                {"type": r.get("memory_type"), "importance": r.get("importance"), "chunk": r.get("chunk")}
                for r in bundle["retrieved"]
            ],
            "private_notes_excluded": True,
        }
        await queue.publish(job, {"type": "context", "context": job.result["context"], "model": model})

        if not model:
            job.status = "failed"
            job.error = "Ollama is not connected or no model is assigned. Your manuscript is unchanged."
            return

        text = await self._stream(job, model, prompt, bundle["slots"]["system_rules"])
        if job.cancel_event.is_set():
            return
        profile = bundle.get("profile") or {}
        if (profile.get("language") or "").startswith("fa"):
            style = (await store.get_setting("persian_style", "mixed")) or "mixed"
            text = prepare_persian_prose(text, style=style)
            job.streamed_text = text

        issues = self._rule_continuity(bundle, text)
        job.result["continuity"] = [i.as_dict() for i in issues]
        await self._store_issues(pdb, job, bundle, issues)
        job.status = "reviewing"
        job.result["draft"] = text
        job.result["original"] = (bundle["scene"] or {}).get("content") or ""
        await queue.publish(job, {"type": "reviewing", "continuity": job.result["continuity"]})

    def _request_text(self, job: JobRecord, bundle: dict[str, Any]) -> str:
        scene = bundle["scene"]
        existing = scene.get("content") or ""
        kind = job.job_type
        if kind == "continue_scene":
            return (
                "Continue this scene from the end. Do not repeat the last paragraph.\n\n"
                f"Existing scene:\n{existing}\n\nInstruction: {job.payload.get('instruction') or ''}"
            )
        if kind == "rewrite_chapter":
            return (
                "Rewrite the chapter/scene. Preserve locked facts and character voice.\n\n"
                f"Current text:\n{existing}\n\nInstruction: {job.payload.get('instruction') or ''}"
            )
        if kind == "generate_chapter":
            return (
                "Write the full chapter as a sequence of scenes if needed, starting from this scene plan. "
                "Every scene needs purpose, change, conflict, outcome, and momentum.\n"
                f"Existing text (may be empty):\n{existing}"
            )
        return (
            "Write the next scene from the plan. Do not summarize. Write prose.\n"
            f"Existing text (may be empty):\n{existing}\n"
            f"{job.payload.get('instruction') or ''}"
        )

    async def _rewrite_selection(self, job: JobRecord, model: str | None) -> None:
        selection = job.payload.get("selection") or ""
        action = job.payload.get("action") or "rewrite"
        instruction = REWRITE_INSTRUCTIONS.get(action, REWRITE_INSTRUCTIONS["rewrite"])
        extra = job.payload.get("instruction") or ""
        pdb = await store.open_project(job.project_id)
        ctx = ContextAssembler(pdb)
        scene_id = job.payload.get("scene_id")
        bundle = await ctx.build_for_scene(scene_id) if scene_id else {"slots": {
            "system_rules": SYSTEM_RULES,
            "book_style": "",
            "story_bible": "",
            "scene_goal": "",
            "character_context": "",
            "retrieved_memory": "",
            "writing_rules": "",
            "current_request": "",
        }, "token_parts": {}, "retrieved": []}
        request = f"{instruction}\n{extra}\n\nPassage:\n{selection}"
        prompt = ctx.render("editing", bundle["slots"], request)
        job.context_tokens = estimate_tokens(prompt)
        if not model:
            job.status = "failed"
            job.error = "Ollama is not connected. Selection was not overwritten."
            return
        text = await self._stream(job, model, prompt, SYSTEM_RULES)
        job.result["original"] = selection
        job.result["draft"] = text
        job.status = "reviewing"

    async def _propose_idea(self, job: JobRecord, model: str | None) -> None:
        idea = job.payload.get("core_idea") or ""
        language = job.payload.get("language") or "en"
        tmpl = library.get("idea_propose")
        prompt = tmpl.render(
            system_rules=SYSTEM_RULES,
            book_style=language,
            story_bible="",
            scene_goal="",
            character_context="",
            retrieved_memory="",
            writing_rules="",
            current_request=idea,
        )
        if not model:
            job.status = "failed"
            job.error = "Ollama is not detected. You can still create the book and fill the bible yourself."
            return
        text = await self._stream(job, model, prompt, SYSTEM_RULES, json_mode=True)
        proposal, notes = parse_model(text, IdeaProposal)
        job.result["proposal"] = proposal.model_dump()
        job.result["repair_notes"] = notes
        job.status = "completed"

    async def _extract(self, job: JobRecord, model: str | None) -> None:
        pdb = await store.open_project(job.project_id)
        ms = ManuscriptService(pdb)
        chapter_id = job.payload.get("chapter_id")
        scene_id = job.payload.get("scene_id")
        text = job.payload.get("text") or ""
        if not text and scene_id:
            scene = await ms.get_scene(scene_id)
            text = (scene or {}).get("content") or ""
        raw = ""
        if model:
            prompt = library.get("extraction").render(
                system_rules=SYSTEM_RULES,
                book_style="",
                story_bible="",
                scene_goal="",
                character_context="",
                retrieved_memory="",
                writing_rules="",
                current_request=text,
            )
            raw = await self._stream(job, model, prompt, SYSTEM_RULES, json_mode=True)
        else:
            raw = json.dumps(
                {
                    "events": [{"summary": text[:400]}],
                    "new_facts": [],
                    "character_changes": [],
                    "relationship_changes": job.payload.get("relationship_changes") or [],
                    "objects": [],
                    "secrets": [],
                    "locations": [],
                    "unresolved_questions": [],
                    "foreshadowing": [],
                    "scene_summary": text[:280],
                    "chapter_summary": text[:400],
                }
            )
        extracted, notes = parse_extracted(raw)
        applied = await self._apply(pdb, extracted, chapter_id, scene_id)
        job.result["extracted"] = extracted.model_dump()
        job.result["applied"] = applied
        job.result["repair_notes"] = notes
        job.status = "completed"

    async def _apply(self, pdb, extracted: ExtractedMemory, chapter_id, scene_id) -> dict[str, Any]:
        ms = ManuscriptService(pdb)
        bible = await ms.bible()
        characters = await ms.list_characters()
        rels = await ms.list_relationships()
        name_map = { (c.get("name") or "").lower(): c for c in characters }
        rel_map = {}
        for r in rels:
            a = next((c["name"].lower() for c in characters if c["id"] == r["from_character_id"]), "")
            b = next((c["name"].lower() for c in characters if c["id"] == r["to_character_id"]), "")
            if a and b:
                rel_map[(a, b)] = r
        locked_chars = {c["id"] for c in characters if c.get("locked")}
        mem = MemoryService(pdb)
        return await mem.apply_extracted(
            extracted,
            chapter_id=chapter_id,
            scene_id=scene_id,
            locked_bible_fields=bible.get("locked_fields") or [],
            locked_character_ids=locked_chars,
            name_to_character=name_map,
            name_to_relationship=rel_map,
        )

    async def accept_draft(self, project_id: str, scene_id: str, text: str, job_id: str | None = None) -> dict[str, Any]:
        pdb = await store.open_project(project_id)
        ms = ManuscriptService(pdb)
        scene = await ms.get_scene(scene_id)
        if not scene:
            raise KeyError(scene_id)
        if scene.get("content"):
            await ms.add_version(scene_id, scene["content"], "manual", "pre-accept snapshot")
        await ms.add_version(scene_id, text, "generate", job_id or "accept")
        saved = await ms.save_scene_content(scene_id, text)
        await ms.upsert_scene({"status": "accepted"}, scene_id)
        assignments = await store.model_assignments()
        extract_job = await queue.enqueue(
            project_id,
            "extract_memory",
            {"scene_id": scene_id, "chapter_id": scene["chapter_id"], "text": text},
            model_name=assignments.get("summarization"),
        )
        await store.update_catalog_counts(project_id)
        return {"scene": saved, "extract_job_id": extract_job.id}

    async def _stream(self, job: JobRecord, model: str, prompt: str, system: str, json_mode: bool = False) -> str:
        req = GenerateRequest(prompt=prompt, system=system, model=model, json_mode=json_mode)
        pieces: list[str] = []
        async for chunk in self.provider.generate(req, job.cancel_event):
            if job.pause_event.is_set():
                job.status = "paused"
                await queue.publish(job, {"type": "status", "status": "paused"})
                break
            if chunk.error:
                if chunk.error == "canceled":
                    job.status = "canceled"
                    break
                job.error = chunk.error
                # Preserve generated text so the user can resume
                break
            if chunk.text:
                pieces.append(chunk.text)
                job.streamed_text = "".join(pieces)
                await queue.publish(job, {"type": "token", "text": chunk.text})
            if chunk.done:
                break
        return "".join(pieces)

    def _rule_continuity(self, bundle: dict[str, Any], text: str):
        objects = []
        # objects come later via memory; load from bundle secrets/characters
        return run_checks(
            scene_text=text,
            pov_character=bundle.get("pov"),
            characters=bundle.get("characters") or [],
            secrets=bundle.get("secrets") or [],
            objects=objects,
            scene_location_name=(bundle.get("location") or {}).get("name"),
            involved_ids=[c["id"] for c in (bundle.get("characters") or [])],
        )

    async def _store_issues(self, pdb, job: JobRecord, bundle: dict[str, Any], issues) -> None:
        scene = bundle.get("scene") or {}
        chapter = bundle.get("chapter") or {}
        for issue in issues:
            await pdb.execute(
                """
                INSERT INTO continuity_issues (
                    id, chapter_id, scene_id, job_id, severity, category, message, details_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    new_id(),
                    chapter.get("id"),
                    scene.get("id"),
                    job.id,
                    issue.severity,
                    issue.category,
                    issue.message,
                    json.dumps(issue.details, ensure_ascii=False),
                ),
            )


async def preview_context(project_id: str, scene_id: str) -> dict[str, Any]:
    pdb = await store.open_project(project_id)
    ctx = ContextAssembler(pdb)
    bundle = await ctx.build_for_scene(scene_id)
    assignments = await store.model_assignments()
    budget = int((await store.get_setting("default_context_tokens", "32000")) or "32000")
    prompt = ctx.render("writing", bundle["slots"], "(current request placeholder)")
    return {
        "tokens_used": estimate_tokens(prompt),
        "token_budget": budget,
        "parts": bundle["token_parts"],
        "slots": bundle["slots"],
        "retrieved": bundle["retrieved"],
        "model_assignments": assignments,
        "private_notes_excluded": True,
        "research_excluded": True,
    }
