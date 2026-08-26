# StorySmith desktop

Vite + React + TypeScript UI. Tauri 2 wraps it for Windows (macOS/Linux later).

```bash
npm install
npm run dev          # http://127.0.0.1:1420
npm run tauri dev    # native window (requires Rust + WebView)
```

The UI talks to the local backend at `http://127.0.0.1:17890` (`VITE_API_URL` to override).
