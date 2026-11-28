# ContextCue — Privacy-First Local AI Meeting Assistant

**ContextCue** is a 100% local, zero-cloud real-time AI meeting assistant for **Google Meet**. It combines a **Chrome Manifest V3 Extension** (tab audio capture + draggable frosted-glass Shadow DOM overlay) with a **Local Python/FastAPI Companion Service** (`127.0.0.1:8765`) for on-device Voice Activity Detection, Speech-to-Text (`faster-whisper`), Hybrid RAG document search (`SQLite FTS5 BM25` + `ONNX all-MiniLM-L6-v2` + `Reciprocal Rank Fusion`), and local LLM answer generation via **Ollama**.

> **Zero Cloud Audio. Zero Paid APIs. Zero Hallucinated Numbers.**
> Meeting audio, live transcripts, uploaded PDFs/DOCX/TXT files, vector embeddings, and LLM inference run entirely on your machine.

---

## Key Features

- **Real-Time Google Meet Tab Audio Capture (`16 kHz Mono PCM`):** Captures remote participants' audio via Chrome's `tabCapture` + Offscreen `AudioWorklet` while keeping call audio completely audible through your speakers.
- **On-Device Voice Activity Detection & Whisper STT:** Buffers natural speech utterances (`600 ms` end-of-speech silence confirmation with mid-sentence pause protection) and transcribes locally on CPU (`faster-whisper base.en`, `int8`) seeded with domain vocabulary from your uploaded documents.
- **Automatic Question Detection & Non-Preemptive FIFO Queue:** Detects direct questions, indirect requests, and conversational prompts while ignoring casual chit-chat. Back-to-back questions enter a FIFO queue (`1 active + up to 5 queued`) so an in-progress answer is never cut off.
- **Hybrid RAG with Instant Source-Excerpt Fast Path:**
  - Parses `.pdf`, `.docx`, and `.txt` documents page-by-page before or during a call.
  - Combines **SQLite FTS5 (BM25)** keyword search with **ONNX CPU (`all-MiniLM-L6-v2`, 384-dim)** semantic embeddings via **Reciprocal Rank Fusion (RRF)** and typo-tolerant matching.
  - **Source-Excerpt Fast Path (`< 15 ms` retrieval):** Returns exact single-sentence document facts with filename and page citations immediately without waiting for LLM generation.
- **3-Way Answer Policy Router (`Automatic` | `Document-Only` | `General-Only`):**
  - **Grounded Document Answers:** Synthesizes answers strictly from retrieved passages with clickable **filename + page number + verbatim excerpt** citations.
  - **Strict Hallucination Guard (`Abstain`):** When a meeting/document fact is not in the uploaded files, ContextCue explicitly abstains (*"The provided material does not establish the answer."*) instead of inventing budgets, dates, or phone numbers.
  - **Multi-Document Follow-Up & Ambiguity Resolution:** Tracks rolling conversation context to resolve follow-ups (*"What is the budget for the event?"*) or prompts for clarification when multiple event documents are selected.
- **Draggable Frosted-Glass Shadow DOM Overlay:** Injects an isolated, draggable, and minimizable glassmorphic card directly inside Google Meet with live status badges, policy switcher, and `Pause` / `Clear Queue` / `Stop` controls.

---

## System Architecture

```mermaid
flowchart TD
    subgraph Chrome["Google Chrome (Manifest V3 Extension)"]
        Meet["Google Meet Tab (https://meet.google.com/*)"]
        Overlay["Draggable Shadow DOM Overlay Card (overlay.ts)"]
        Popup["Extension Popup & Document Manager (popup.ts)"]
        SW["Background Service Worker (service-worker.ts)"]
        Offscreen["Offscreen Document + AudioWorklet 16 kHz Mono PCM (offscreen.ts)"]

        Meet -->|"Tab Audio Stream (Speaker Passthrough Active)"| Offscreen
        Popup -->|"Start / Stop / Upload / Select Docs"| SW
        Overlay <-->|"State Updates & Controls (Pause / Stop / Policy / Drag)"| SW
    end

    subgraph Backend["Local FastAPI Companion Service (127.0.0.1:8765)"]
        WS["WebSocket Stream (WS /sessions/{id}/stream)"]
        REST["REST API (/health, /documents, /sessions, /ask)"]
        VAD["SpeechBufferVAD (600 ms End-Silence, 12 s Max Cap)"]
        STT["Local CPU Speech-to-Text (faster-whisper base.en int8)"]
        Dedup["Utterance Deduplicator"]
        Detector["Rule-Based QuestionDetector"]
        Queue["FIFO QuestionQueue (1 Active, Max 5 Pending)"]
        Router["3-Way Policy Router (Auto / Doc-Only / Gen-Only)"]

        subgraph RAG["Local Hybrid Retrieval Engine"]
            Parser["Page-Preserving Parser (pypdf / DOCX / TXT)"]
            FTS["SQLite FTS5 BM25 Keyword Index"]
            ONNX["ONNX CPU Embedder (all-MiniLM-L6-v2, 384-dim)"]
            RRF["Reciprocal Rank Fusion (k=60) + Fast-Path Excerpt"]
        end

        subgraph LLM["Local Answer Provider (127.0.0.1:11434)"]
            Ollama["Ollama Local LLM (qwen2.5:1.5b CPU / qwen3:4b GPU)"]
        end
    end

    Offscreen -->|"Sequenced 200 ms Binary PCM Frames"| WS
    Popup -->|"X-Session-Token Authenticated HTTP"| REST
    REST --> Parser
    Parser --> FTS
    Parser --> ONNX
    WS --> VAD
    VAD -->|"Complete Utterance PCM"| STT
    STT --> Dedup
    Dedup --> Detector
    Detector -->|"Detected Question + Rolling Transcript"| Queue
    Queue --> Router
    Router <--> FTS
    Router <--> ONNX
    FTS --> RRF
    ONNX --> RRF
    RRF -->|"Top Grounded Passages + Page Citations"| Router
    Router <-->|"Strictly Grounded Prompt or General Prompt"| Ollama
    Router -->|"answer_final JSON (Text, Mode Badge, File + Page Excerpt)"| WS
    WS -->|"Live Events"| SW
```

---

## Quick Start

For full step-by-step installation instructions on **Windows 11** and **Ubuntu Linux**, see **[SETUP.md](./SETUP.md)**.

### 1. Start the Local Companion Service (One Command)

**Ubuntu / Linux:**
```bash
./start-local.sh
```

**Windows 11 (PowerShell):**
```powershell
.\start-local.ps1
```

The launcher verifies Ollama (`127.0.0.1:11434`), builds the Chrome extension into `extension/dist`, starts the FastAPI server on `http://127.0.0.1:8765`, and prints your `SESSION_TOKEN` (default: `local-dev-token-8765`).

### 2. Load the Chrome Extension

1. Open Google Chrome and navigate to `chrome://extensions`.
2. Enable **Developer mode** (top-right toggle).
3. Click **Load unpacked** and select the `extension/dist` folder.

### 3. Use in Google Meet

1. Join or open a Google Meet call (`https://meet.google.com/...`).
2. Click the **ContextCue** extension icon in the Chrome toolbar.
3. Paste the `SESSION_TOKEN` (`local-dev-token-8765`) and click **Save Token**.
4. Upload your meeting documents (`.pdf`, `.docx`, or `.txt`), keep them checked, select your answer policy (`Automatic`, `Document-Only`, or `General-Only`), and click **Start Listening**.
5. Drag the floating **ContextCue** overlay anywhere on your Google Meet screen. Whenever a participant asks a question, the detected question, grounded answer, mode badge, and expandable source citation appear automatically.

---

## Evaluation & Benchmarks

Tested on our 50-item held-out evaluation benchmark (`evaluation/held-out/held_out_questions.json`):

| Metric | Result |
|---|---|
| **Overall Held-Out Evaluation Pass Rate (`n = 50`)** | **`48 / 50` (`96.0%`)** |
| **Question Detection Precision & Recall** | **`100.0%` Precision / `100.0%` Recall** (`TP=40, TN=10, FP=0, FN=0`) |
| **Direct & Paraphrased Document Fact Accuracy** | **`20 / 20` (`100.0%`)** exact facts + **`100.0%`** file & page citation accuracy |
| **General Knowledge Routing Accuracy** | **`10 / 10` (`100.0%`)** routed to `general` with zero false citations |
| **Multi-Document Ambiguity Clarification** | **`4 / 4` (`100.0%`)** prompted *"Which event do you mean?..."* |
| **Hallucination Guard on Missing Facts** | **`0` fabricated numbers or names across all missing-fact queries** |
| **Hybrid Retrieval Latency (`FTS5 + ONNX + RRF`)** | **`10 ms` median** (`p95 = 16 ms`) |
| **Source-Excerpt Fast-Path Total Latency** | **`~1.7s – 1.9s`** from end of speech (`< 15 ms` generation) |

---

## Repository Structure

```text
ContextCue/
├── backend/
│   ├── app/
│   │   ├── api/          # REST endpoints (/health, /documents, /sessions, /ask)
│   │   ├── audio/        # SpeechBufferVAD (600ms silence) & LocalWhisperSTT (base.en int8)
│   │   ├── detection/    # Rule-based QuestionDetector & FIFO QuestionQueue
│   │   ├── providers/    # LocalOllamaProvider (qwen2.5:1.5b / qwen3:4b)
│   │   ├── retrieval/    # PDF/DOCX/TXT parser, SQLite FTS5 + ONNX RRF index, 3-way policy router
│   │   └── sessions/     # WebSocket 16kHz PCM audio stream & session manager
│   └── tests/            # Automated pytest suite (VAD, STT, RAG, routing, security, reliability)
├── extension/
│   ├── public/           # Manifest V3 config & 16kHz PCM AudioWorklet processor
│   └── src/
│       ├── background/   # Service worker managing tabCapture, offscreen audio & WebSocket
│       ├── content/      # Draggable frosted-glass Shadow DOM overlay inside Google Meet
│       ├── offscreen/    # AudioContext passthrough + worklet binary framing
│       └── popup/        # Extension popup for token auth, document uploads & policy selection
├── demo-data/            # Sample event plans (PDF & TXT) for quick testing
├── evaluation/           # Development (20 items) & held-out (50 items) benchmark sets
├── scripts/              # Evaluation runner & cross-platform startup scripts
├── start-local.sh        # One-command launcher for Ubuntu / Linux
├── start-local.ps1       # One-command launcher for Windows 11 PowerShell
└── SETUP.md              # Step-by-step installation & troubleshooting guide
```

---

## Security & Privacy Guarantees

- **Strict Loopback Binding:** The FastAPI backend binds exclusively to `127.0.0.1:8765` and Ollama runs locally on `127.0.0.1:11434`. Neither service is exposed to the local network or the internet.
- **Origin & Session Token Enforcement:** Every HTTP and WebSocket request validates the Chrome extension origin and requires the local `X-Session-Token` header.
- **In-Memory Audio & Transcripts:** Raw PCM audio frames and rolling meeting transcripts exist only in volatile RAM during an active session and are wiped immediately when the session stops.
