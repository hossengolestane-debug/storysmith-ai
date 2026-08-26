#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/backend"
if [[ ! -d .venv ]]; then
  python3 -m venv .venv
  .venv/bin/pip install -e ".[dev]"
fi
"$ROOT/backend/.venv/bin/python" -m storysmith.main &
BACK_PID=$!
trap 'kill $BACK_PID' EXIT
cd "$ROOT/desktop"
if [[ ! -d node_modules ]]; then
  npm install
fi
npm run dev
