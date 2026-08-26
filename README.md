# StorySmith AI

A local desktop novel studio — manuscript IDE, story bible, and writing room — powered only by models you run in [Ollama](https://ollama.com). Manuscripts never leave this computer. There is no chatbot.

StorySmith is for novelists (romance, drama, mystery, fantasy, thriller), including Persian-language writers. The default theme is **Midnight**: calm, dark, and literary.

## What Phase 1 does

A novelist can:

1. Install Ollama and this app (see [docs/SETUP.md](docs/SETUP.md)).
2. Create a book (title, language, genre, POV, intensity, idea).
3. Fill the Story Bible and Character Bible; **lock** inviolable facts.
4. Plan chapters and scenes; write in a RTL/LTR manuscript editor.
5. Generate or continue a scene through local Ollama with streaming, Stop / Pause / Resume.
6. Inspect **exactly** which memory will be sent (context budget + viewer). Private notes are excluded.
7. Review a diff, accept or reject. Accepting extracts structured memory and can update relationships.
8. See continuity warnings (knowledge boundaries, objects, dead characters, basic teleport).
9. Restore chapter versions, export DOCX / Markdown / TXT, and backup or restore a `.storysmith` archive.

If Ollama is down, writing, autosave, export, and backup still work. Generation fails gracefully and keeps your text.

## Repository

```
backend/     Python FastAPI, SQLite, RAG, continuity, export
desktop/     React + TypeScript UI and Tauri 2 shell
docs/        Setup and architecture
```

## Run (Windows)

```powershell
# 1) Ollama must be installed and (optionally) a model pulled
# 2) Backend
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -e ".[dev]"
storysmith-backend

# 3) Desktop (second terminal)
cd desktop
npm install
npm run dev
```

Open `http://127.0.0.1:1420`. Default API: `http://127.0.0.1:17890`. Default Ollama: `http://127.0.0.1:11434`.

```powershell
cd backend
.\.venv\Scripts\activate
pytest
```

Full install notes for Windows, macOS, and Linux: [docs/SETUP.md](docs/SETUP.md). Design notes: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Privacy

Manuscripts are processed on this computer. StorySmith does not require any paid cloud AI for a core path. Logs do not include full manuscript text unless debug mode is on.

## Intentionally deferred

Full timeline engine, secrets/foreshadowing graphs, relationship graph UI, pacing charts, quality scoring, PDF/EPUB, multi-agent orchestration, and beta-reader tools. Tables and tree entries exist so those features can land without another schema rewrite.
