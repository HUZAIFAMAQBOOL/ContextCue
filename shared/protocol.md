# Shared Wire Protocol (`v1`)

This file is the single source of truth between `extension/` and `backend/`.
Change this document first (with team review) before changing any endpoint or WebSocket message shape.

## 1. Base URL & Local Security

- **Host / Port:** `http://127.0.0.1:8765` (loopback only; never `0.0.0.0`)
- **Origin check:** Backend validates `Origin: chrome-extension://<ALLOWED_EXTENSION_ID>` on HTTP and WebSocket requests. No wildcard (`*`) CORS origins.
- **Local session token handshake:**
  1. When the backend starts, it loads `SESSION_TOKEN` from `.env` (or generates a random per-run token and prints it in the terminal).
  2. The user copies that token into the extension popup once (saved in `chrome.storage.local` — never in page code or logs).
  3. Every protected HTTP request sends header `X-Session-Token: <token>`.
  4. The WebSocket connection sends `?token=<token>` on connect (or authenticates in the first `hello` JSON message before audio starts).

---

## 2. HTTP Endpoints

| Method & Path | Auth | Purpose |
|---|---|---|
| `GET /health` | None | Returns service, STT, Ollama, and index readiness |
| `POST /documents` | Token | Upload, validate, parse, and index a PDF/TXT file |
| `GET /documents` | Token | List uploaded documents, collection versions, and status |
| `DELETE /documents/{doc_id}` | Token | Delete file, chunks, and embeddings |
| `POST /sessions` | Token | Start a meeting session (`collection_id`, `policy`, `provider`) |
| `DELETE /sessions/{session_id}` | Token | Stop session and cancel any queued or active jobs |

### Example `GET /health` Response
```json
{
  "protocol_version": "1",
  "status": "ok",
  "provider_mode": "local",
  "stt_ready": false,
  "llm_ready": false,
  "index_ready": false
}
```

---

## 3. WebSocket Stream: `WS /sessions/{session_id}/stream`

Both **binary frames** (audio) and **JSON text frames** (controls and events) travel over this socket.

### Client → Server: Binary Audio Frame
Each binary message carries a small fixed 8-byte little-endian header followed by raw **16 kHz mono Int16 PCM** samples:

| Byte Offset | Size | Type | Meaning |
|---|---|---|---|
| `0..3` | 4 bytes | `uint32` (LE) | Monotonic sequence number (`seq`) |
| `4..7` | 4 bytes | `uint32` (LE) | Sample rate in Hz (must be `16000`) |
| `8..N` | even | `int16[]` (LE) | Mono PCM audio samples (resampled properly from `AudioContext.sampleRate`) |

### Client → Server: JSON Control Messages
```json
{
  "protocol_version": "1",
  "session_id": "sess_123",
  "type": "control",
  "seq": 1,
  "timestamp_ms": 1763970000000,
  "action": "pause | resume | stop | clear_queue | dismiss"
}
```

### Server → Client: JSON Events
Every event includes `protocol_version`, `session_id`, `type`, `seq`, and `timestamp_ms`.

Event types:
- `status` — Overlay state (`listening`, `transcribing`, `queued`, `answering`, `paused`, `error`)
- `transcript` — Partial (`is_final: false`, display only) or final (`is_final: true`) utterance
- `queue_update` — Active `question_id` and FIFO pending list (max 5, with `wait_ms` and overflow warning)
- `answer_chunk` / `answer_final` — Streamed or completed answer
- `error` — Recoverable or fatal error message (never silently switches between local and API mode)

### Example `answer_final` Event
```json
{
  "protocol_version": "1",
  "session_id": "sess_123",
  "question_id": "q_001",
  "type": "answer_final",
  "seq": 14,
  "timestamp_ms": 1763970005120,
  "provider_mode": "local",
  "mode": "document_answer",
  "question_text": "How many stalls did we approve for the winter event?",
  "text": "The committee approved 12 stalls for the winter society event.",
  "sources": [
    {
      "doc_id": "doc_01",
      "filename": "winter_event_plan.pdf",
      "page": 2,
      "excerpt": "The committee approved 12 stalls for the winter society event."
    }
  ],
  "done": true,
  "timings_ms": {
    "eos_wait": 800,
    "stt": 620,
    "queue_wait": 0,
    "retrieval": 95,
    "generation": 1450
  }
}
```
Allowed `mode` values: `source_excerpt` | `document_answer` | `general` | `clarification` | `abstain`.
