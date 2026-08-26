# StorySmith architecture

StorySmith is a local monorepo: a Python FastAPI backend plus a Tauri + React desktop shell. All manuscript data stays on the machine. The only AI transport in Phase 1 is Ollama on localhost.

```
apps / packages
  desktop/          Vite + React + TypeScript UI, Tauri 2 wrapper
  backend/          FastAPI, SQLite, jobs, memory, export
  docs/             Setup and architecture
```

## Data

- **Catalog** (`$STORYSMITH_HOME/catalog.db`): library index, app settings, model-role assignments.
- **Project** (`$STORYSMITH_HOME/library/<slug>/project.db`): one SQLite file per novel.
- Migrations are versioned SQL under `backend/storysmith/db/migrations/`.

## Memory

Hierarchical stores: raw scene text, scene/chapter summaries, character memory, global facts. Retrieval is local (SQLite embeddings + numpy cosine, with a hash-embedding fallback). **Canon** and **research** are separate. Private author notes are never assembled into prompts.

After the author **accepts** a draft, StorySmith extracts structured JSON memory (Pydantic + repair), then updates relationships and facts. Locked bible/character fields are never auto-written.

## Generation

Jobs run on an asyncio queue (`queued → running → reviewing → completed`, plus `failed` / `canceled` / `paused`). Streaming is SSE. If Ollama dies mid-stream, buffered text is kept and Resume is available. The UI always shows a diff before overwrite.

Prompt templates live in `backend/storysmith/prompts/templates/` and can be overridden in `$STORYSMITH_HOME/prompts/` without rebuilding.

## Providers

`LLMProvider` is the plug-in point. Phase 1 ships `OllamaProvider`. Future OpenAI / Anthropic / Gemini / LM Studio / LocalAI adapters implement the same interface. Core paths never require a paid API.

## Intentionally deferred (schema/UI stubs exist)

Timeline engine, secrets graph, foreshadowing tracker, relationship graph visualization, pacing charts, quality scoring, PDF/EPUB, multi-agent orchestration, beta-reader workflow, style-profile import (abstract metrics only — never impersonation).
