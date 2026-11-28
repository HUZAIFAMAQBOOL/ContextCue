# Chrome Extension (Manifest V3)

This folder holds the Chrome extension for Google Meet.

## Planned Folder Structure

- `src/popup/` — Popup UI: backend connection check, session token input, document upload/select/delete, policy switch, Start/Stop buttons.
- `src/background/` — MV3 service worker: coordinates user clicks, tab capture permission, and offscreen lifecycle. Do **not** store durable state in service-worker memory.
- `src/offscreen/` — Offscreen document: owns `tabCapture` audio stream, routes audio back to speakers so you still hear the call, runs the AudioWorklet resampler (16 kHz mono PCM), and owns the WebSocket to `127.0.0.1:8765`.
- `src/content/` — Content script injected into `https://meet.google.com/*`: renders the Shadow DOM overlay panel and forwards button clicks only (never calls the backend directly).
- `public/` — Static assets, icons, and the standalone AudioWorklet processor script (kept static to avoid Vite/MV3 CSP bundling issues).

## Rules

- Package all JavaScript/WASM locally inside the extension (no remote code).
- Minimal permissions only (`tabCapture`, `offscreen`, `storage`, `activeTab`).
- Never store or log API keys in extension page code or the overlay.
- Follow the wire format in `../shared/protocol.md`.
