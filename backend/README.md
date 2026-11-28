# Local Python Companion App (FastAPI)

Runs locally on `127.0.0.1:8765` (never exposed to the network). Handles audio reception, local speech recognition, question detection, FIFO queuing, document search (RAG), and local Ollama answer generation.

## Module Layout (Clean Separation for 4-Person Team)

- `app/api/` — FastAPI HTTP routes (`/health`, `/documents`, `/sessions`) and upload validation.
- `app/sessions/` — Active session state, local token/origin checks, and WebSocket stream handler.
- `app/audio/` — Sequence validation, Silero VAD (CPU), and `faster-whisper` local STT (CPU `int8`).
- `app/detection/` — Rule-based question/request detector, de-duplication, and FIFO queue (max 5 pending).
- `app/retrieval/` — PDF/TXT parsing (`pypdf`), chunking, SQLite FTS5 keyword search, CPU embeddings + NumPy cosine similarity, rank fusion, and routing policies.
- `app/providers/` — Abstract `AnswerProvider` interface + local Ollama provider (`local` default). Optional Phase 3B API provider stays disabled behind `ENABLE_API_MODE=false`.
- `tests/` — Automated `pytest` suite covering question detection, queue order, retrieval citations, abstention, and session lifecycle.

## Python & Lightweight CPU Notes

- Recommended Python version: **Python 3.11 or 3.12** (AI packages like `faster-whisper` and `onnxruntime` may lack prebuilt wheels on Python 3.14).
- All default settings in `../.env.example` are tuned to run on **CPU only** (Ubuntu or Windows 11) first; machines with an NVIDIA GPU can offload the Ollama answer model to GPU.
- Never commit `.venv/`, `data/`, SQLite `.db` files, or downloaded model weights.
