# Helper & Launcher Scripts

Cross-platform scripts so both Ubuntu Linux and Windows 11 teammates can start and test the companion app easily.

## Planned Scripts

- `start-local.sh` — Starts the local FastAPI backend on Ubuntu/Linux (added in Phase 1 / finalized in Phase 5).
- `start-local.ps1` — Starts the local FastAPI backend on Windows 11 PowerShell (finalized in Step 5.4).
- `replay_audio.py` — Offline audio replay harness (added in Phase 1/2) that streams a recorded test `.wav` file straight to `WS /sessions/{id}/stream` so teammates can test VAD, STT, question detection, queue, and RAG in seconds without opening a live Google Meet call.
