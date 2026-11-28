---
trigger: glob
globs: "**/extension/**, *.ts, *.tsx, manifest.json"
description: "Chrome Manifest V3 extension architecture, offscreen audio capture, AudioWorklet resampling, and Shadow DOM overlay rules."
---

# Chrome Extension Rules (Distilled from README §8)

- **Stack:** Desktop Chrome, Manifest V3, TypeScript, HTML/CSS, Vite. Package all JS/WASM inside the extension—**no remote executable code**.
- **Component boundaries:**
  - **Popup/options:** connection status, document upload/select/delete, policy mode, optional name aliases, Start/Stop.
  - **Service worker:** coordinates user actions, permissions, session setup. **Never store durable state in service worker memory** (it can be terminated).
  - **Offscreen document:** owns the `tabCapture` stream, Web Audio / `AudioWorklet` processing, WebSocket to `127.0.0.1:8765`, reconnects, and clean teardown.
  - **Content script:** renders the **Shadow DOM** overlay only and forwards button clicks. Must **never** call the model service directly.
- **Audio capture:**
  - Requires an explicit user click (Start).
  - Route captured tab audio back to speakers so the user still hears the Google Meet call.
  - Stop all media tracks cleanly on Stop or tab close.
  - Read the real `AudioContext.sampleRate` and **properly resample to 16 kHz mono PCM** frames with sequence numbers. Never relabel 48 kHz as 16 kHz; never glue arbitrary `MediaRecorder` chunks as standalone audio files.
- **Minimal permissions:** `tabCapture`, `offscreen`, `storage`, `activeTab`, `scripting` (only if needed); narrow host permissions for Google Meet and `127.0.0.1` only.
- **API-key safety (Phase 3B):** Never store or display API keys in content scripts, overlay, logs, or extension source; send key once to the local companion app over `127.0.0.1`. Overlay must always display a **Local** or **Cloud (API)** badge and never switch modes silently.
