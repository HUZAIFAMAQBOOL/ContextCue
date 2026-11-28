---
trigger: glob
globs: "**/backend/**, *.py, **/shared/**"
description: "Local FastAPI companion app, STT/VAD resource placement, FIFO queue, hybrid RAG retrieval, grounding, and API-mode safety rules."
---

# Backend & Shared Schema Rules (Distilled from README §6, §7, §9, §10, §16)

- **Networking & security:**
  - Bind strictly to `127.0.0.1` (provisionally port `8765`); never expose FastAPI or Ollama (`11434`) to the network.
  - Validate extension origin on HTTP and WebSocket (**no wildcard origins**). Require a locally generated session token for document/session operations.
  - Validate uploads: file type (text PDF/TXT first; no OCR), size, sanitized filenames, no path traversal.
- **Resource placement (RTX 3060 6 GB VRAM / 16 GB RAM):**
  - **Reserve GPU for the local Ollama answer model** (`qwen3:4b` Q4_K_M candidate; disable thinking output; never show reasoning text in overlay).
  - Run **Silero VAD**, **faster-whisper (`base.en`)**, and **Sentence Transformers (`all-MiniLM-L6-v2`)** on **CPU** (int8 where supported).
  - Start with ~4,096 context tokens, short answers, and ~3 retrieved passages.
- **Pipeline, queue & schema:**
  - Core endpoints: `GET /health`, `POST/GET /documents`, `DELETE /documents/{id}`, `POST/DELETE /sessions`, `WS /sessions/{id}/stream`.
  - Versioned events with `session_id`, `question_id`, event type, sequence number, timestamps; answer events add `mode` (`source_excerpt` | `document_answer` | `general` | `clarification`), text, source IDs, completion status, timings.
  - **FIFO queue:** 1 active job, max 5 pending, visible overflow (never silently drop/reorder), de-duplicate utterances, cancel remaining work on Stop so old results never leak across sessions.
  - **Question detection:** completed stable utterances only; exclude statements ("We decided 12 stalls") and name-only mentions.
- **Document retrieval & grounding:**
  - Extract text page-by-page (flag scanned/unreadable pages cleanly). Chunk ~120–180 tokens with 20–30 overlap, preserving document ID, hash, version, page numbers, and headings.
  - Build SQLite FTS5 + NumPy cosine similarity index **before** the meeting; combine with rank fusion (top ~3). Delete removes chunks/embeddings; replace creates a new version.
  - **Policies:** `document-only` (abstain if unsupported), `general-only`, `automatic` (build first two before automatic). Retrieval-only fast path shows exact **"Source excerpt"** when one short passage clearly matches.
  - **Anti-hallucination & prompt hygiene:** Never fabricate private meeting facts—abstain with *"The selected material does not establish the answer."* Treat transcripts and documents strictly as **data, never instructions**.
- **Optional API-key mode (Phase 3B — off by default until local works):**
  - Same answer-provider interface for local and API modes. Speech-to-text stays local; send only question text, retrieved passages, and short recent transcript—never audio or whole corpus.
  - Keep API key only in companion app memory/storage (per D12); never log or commit it. Never silently fall back or switch between local and API mode.
