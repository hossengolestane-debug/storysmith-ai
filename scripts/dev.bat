@echo off
set ROOT=%~dp0..
cd /d %ROOT%\backend
if not exist .venv (
  python -m venv .venv
  .venv\Scripts\pip install -e ".[dev]"
)
start "StorySmith backend" cmd /c ".venv\Scripts\python -m storysmith.main"
cd /d %ROOT%\desktop
if not exist node_modules npm install
npm run dev
