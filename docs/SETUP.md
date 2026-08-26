# StorySmith setup

## Windows 11 (primary)

### 1. Install Ollama

1. Download Ollama from [https://ollama.com](https://ollama.com) and install it.
2. Confirm it answers locally:

```powershell
curl http://127.0.0.1:11434/api/tags
```

3. Pull a model **you** choose. StorySmith never downloads models automatically.

```powershell
ollama pull llama3.1
```

Smaller machines: prefer a 3B–8B instruct model. Assign different models in **Settings → Model assignments** for planning, writing, editing, continuity, dialogue, summarization, and embeddings.

### 2. Install Python 3.11+ and Node.js 20+

From python.org and nodejs.org, or `winget install Python.Python.3.12 OpenJS.NodeJS.LTS`.

### 3. Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -e ".[dev]"
storysmith-backend
```

The API binds to `http://127.0.0.1:17890` only.

### 4. Desktop (development)

In a second terminal:

```powershell
cd desktop
npm install
npm run dev
```

Open `http://127.0.0.1:1420` in the desktop window, or run the Tauri shell:

```powershell
npm run tauri dev
```

Tauri packaging for Windows additionally needs the WebView2 runtime (already on Windows 11) and a Rust toolchain (`https://rustup.rs`).

### 5. Point at Ollama

Settings → custom URL (default `http://127.0.0.1:11434`) → **Test connection** → assign models.

If Ollama is down, you can still create a book, fill the bible, write, autosave, export, and backup. Generation shows a clear error and does not destroy text.

## macOS / Linux

Same steps: Ollama, Python venv, `storysmith-backend`, `npm run dev` or `npm run tauri dev`. Data lives in:

| OS | Default data directory |
| --- | --- |
| Windows | `%APPDATA%\StorySmith` |
| macOS | `~/Library/Application Support/StorySmith` |
| Linux | `~/.local/share/storysmith` |

Override with `STORYSMITH_HOME`.

## Tests

```powershell
cd backend
.\.venv\Scripts\activate
pytest
```

## Privacy

Manuscripts are processed on this computer. StorySmith does not send book text to paid cloud APIs. Logs record errors, Ollama connectivity, and database events — not full manuscript text unless debug mode is enabled.
