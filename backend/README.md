# StorySmith backend

Local FastAPI service. Manuscripts stay on this machine.

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -e ".[dev]"
storysmith-backend
```

API listens on `http://127.0.0.1:17890`. Docs: `/api/docs`.

```bash
pytest
```
