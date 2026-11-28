# ContextCue — Local Meeting Assistant: Final Semester Project Report

**Course Deliverable:** AI Semester Project Final Report (Phase 5 — Step 5.6)
**Submission Deadline:** 7 December 2026
**Report Date:** 28 November 2026
**Checkpoint:** `checkpoint-5.6`

---

## 1. Project Overview & Problem Statement

During live online meetings in Google Meet, participants frequently ask factual questions about project documents, event plans, budgets, schedules, or general technical concepts. Looking up exact figures across multi-page PDFs, DOCX files, or text notes while actively participating in a call causes delays and breaks conversational flow. At the same time, sending live meeting audio and internal documents to external cloud APIs creates privacy, cost, and compliance concerns.

**ContextCue (Local Meeting Assistant)** solves this by combining:
1. **A Chrome Manifest V3 Extension (`extension/`)** that captures Google Meet tab audio (`chrome.tabCapture` + Offscreen `AudioWorklet`) while preserving normal speaker passthrough, and renders a draggable, translucent Shadow DOM overlay card directly inside the Google Meet tab.
2. **A Local Python/FastAPI Companion Service (`backend/`, bound strictly to `127.0.0.1:8765`)** that performs **100% local Voice Activity Detection (VAD), Speech-to-Text (`faster-whisper base.en`, `int8`), Rule-Based Question Detection, FIFO Question Queuing, Hybrid Document Retrieval (`SQLite FTS5 BM25` + `ONNX CPU all-MiniLM-L6-v2` + `Reciprocal Rank Fusion`), and Grounded Local LLM Answer Generation via Ollama (`qwen2.5:1.5b` / `qwen3:4b`)** with zero outbound cloud inference calls.

---

## 2. System Architecture & Data-Flow Diagram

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
        VAD["SpeechBufferVAD (800 ms End-Silence, 12 s Max Cap)"]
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
            Ollama["Ollama Local LLM (qwen2.5:1.5b CPU / qwen3:4b RTX 3060 GPU)"]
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

## 3. Retrieval vs. Generation & Why Model Training / Fine-Tuning Was Unnecessary

### 3.1 Separating Retrieval from Generation (RAG Architecture)

A key architectural principle of ContextCue is separating **fact lookup (Retrieval)** from **natural-language synthesis (Generation)**:

1. **Deterministic Page-Preserving Parsing & Chunking (`backend/app/retrieval/parser.py`, `index.py`):**
   - Uploaded `.pdf`, `.docx`, and `.txt` files are parsed page-by-page before the meeting begins. Every chunk (`~420 chars` with neighbor context expansion up to `780 chars`) permanently retains its `doc_id`, `filename`, `page_number`, and `version`.
2. **Hybrid Keyword + Semantic Retrieval (`backend/app/retrieval/index.py`):**
   - **Lexical Precision (`SQLite FTS5 BM25`):** Finds exact names, acronyms, dates, phone numbers, and dollar figures (e.g., `Sara Ahmed`, `+92 317 7437597`, `450 dollars`, `12 stalls`).
   - **Semantic Recall (`ONNX CPU all-MiniLM-L6-v2`):** Encodes chunks and queries into 384-dimensional L2-normalized vectors so paraphrased spoken questions (*"vendor booths"* $\rightarrow$ *"stalls"*, *"warm drinks"* $\rightarrow$ *"hot beverages"*) retrieve the right passage even when exact words differ.
   - **Reciprocal Rank Fusion (`RRF, k=60`):** Combines both ranked lists:
     $$\text{RRF}(d) = \frac{1}{k + r_{\text{FTS}}(d)} + \frac{1.15}{k + r_{\text{sem}}(d)} + 0.04 \cdot \cos(q, d)$$
3. **Retrieval-Only Source-Excerpt Fast Path (`select_source_excerpt_fast_path`):**
   - When a single crisp sentence in the top chunk directly answers a fact question, ContextCue returns that sentence immediately as `mode="source_excerpt"` in **`7–19 ms`** without waiting for the LLM.
4. **Grounded Generation & Strict Abstention (`backend/app/retrieval/routing.py`):**
   - For multi-fact or paraphrased questions, the top retrieved passages (with `[filename, page N]` tags) are passed to the local Ollama model as read-only data.
   - If the retrieved passages do not support a private meeting/document question, the router strictly abstains with `"The provided material does not establish the answer."` (`mode="abstain"`) rather than guessing or hallucinating numbers.

### 3.2 Why Model Training or Fine-Tuning Was Unnecessary (and Counterproductive)

Training or fine-tuning a language model on user documents was deliberately avoided for four fundamental reasons:
1. **Dynamic, Ephemeral Meeting Documents:** Users upload new or updated event plans (`v1 -> v2`), proposals, and lecture notes minutes before a call. Pre-computing FTS5 + ONNX embeddings takes **under 1 second** per document at upload time, whereas fine-tuning an LLM takes hours of GPU compute per document update.
2. **Immediate Deletion & Collection Scoping:** When a user unchecks a document checkbox (`selected=false`) or deletes a file, its facts must vanish immediately. Fine-tuned model weights cannot selectively "unlearn" a deleted PDF without retraining, whereas our hybrid index removes chunks in milliseconds.
3. **Verifiable Page-Level Citations & Zero Fabricated Numbers:** Fine-tuned models compress facts lossily into neural weights, making them prone to hallucinating plausible-sounding budgets or phone numbers without verifiable page citations. Hybrid RAG + our support checker guarantees that every document answer is backed by an exact `filename`, `page_number`, and verbatim `excerpt`.
4. **Pre-Trained Models Already Excel at Each Sub-Task:**
   - `faster-whisper base.en` (`int8`) is already trained on 680,000+ hours of English speech (and accepts a dynamic `initial_prompt` seeded with proper nouns from the uploaded PDFs).
   - `all-MiniLM-L6-v2` is already trained on over 1 billion sentence pairs for semantic similarity.
   - `qwen2.5:1.5b` / `qwen3:4b` is already instruction-tuned for grounded reading comprehension and general CS knowledge.

---

## 4. Summary of Measured Evaluation Results (Phases 1–5)

*(Full per-item data and tables are in [`docs/EVALUATION_REPORT.md`](./EVALUATION_REPORT.md) and [`evaluation/held-out/held_out_results.json`](../evaluation/held-out/held_out_results.json).)*

- **Held-Out Evaluation Pass Rate (`n = 50`, run once in Step 5.2):** **`48 / 50` (`96.0%`)**
- **Question Detection Precision & Recall:**
  - Development set (`n = 20`): **`100.0%` Precision, `100.0%` Recall** (`TP=14, TN=6, FP=0, FN=0`)
  - Held-out set (`n = 50`): **`100.0%` Precision, `100.0%` Recall** (`TP=40, TN=10, FP=0, FN=0`)
- **Held-Out Category Breakdown:**
  - Direct Document Facts: **`10 / 10` (`100.0%`)** correct facts + **`10 / 10` (`100.0%`)** exact file & page citations
  - Paraphrased Document Facts: **`10 / 10` (`100.0%`)** correct facts + **`10 / 10` (`100.0%`)** exact file & page citations
  - General Knowledge Questions: **`10 / 10` (`100.0%`)** routed to `mode="general"` with `sources=[]`
  - Ambiguous Multi-Doc Follow-Ups: **`4 / 4` (`100.0%`)** asked `"Which event do you mean?..."` (`mode="clarification"`)
  - Non-Questions / Statements: **`10 / 10` (`100.0%`)** ignored (`0` false triggers)
  - Missing Facts: **`4 / 6` (`66.7%`)** formal `abstain` string, and **`6 / 6` (`100.0%`) zero fabricated private numbers**
- **Per-Stage Latency (Ubuntu CPU i5-1145G7):**
  - End-of-speech silence confirmation (`eos_wait`): **`800 ms`**
  - CPU Speech-to-Text (`faster-whisper base.en` `int8`): **`1,174 ms` median** (`p95 = 1,350 ms`)
  - Hybrid Retrieval (`FTS5 + ONNX + RRF`): **`10 ms` median** (`p95 = 16 ms`)
  - Source-Excerpt Fast Path (`mode="source_excerpt"`): **`14 ms` median** (**`1,961 ms` total delay from speech end**, meeting the `< 2.0 s` stretch goal)
  - Full CPU LLM Generation (`qwen2.5:1.5b` `Q4_K_M` CPU): **`4,340 ms` median** on 2–4 sentence held-out answers (`920 ms` median on 1-sentence Phase 2 answers; **`3.26 s – 5.84 s` total delay from speech end on CPU-only hardware**)
- **Memory Footprint:** **`399.4 MB`** backend peak RSS, **`8.75 GiB`** available system RAM under combined load, **`0 MB`** GPU VRAM on the Ubuntu laptop.

---

## 5. Known Limitations & Honest Trade-Offs

1. **CPU-Only LLM Latency vs. 2-Second Stretch Goal:**
   - While the **Source-Excerpt Fast Path** delivers answers in **`~1.96 seconds`** from the end of speech, full 2–4 sentence LLM generation on a CPU-only laptop (`qwen2.5:1.5b` on Intel i5-1145G7) takes **`~3.26 to 5.84 seconds`** total (`800 ms` VAD wait + `~1.17 s` Whisper STT + `~1–4.3 s` CPU token generation). Running Ollama on an NVIDIA RTX 3060 GPU laptop eliminates the CPU generation bottleneck.
2. **Text-Based Documents Only (No OCR for Scanned Images):**
   - ContextCue supports text-based `.pdf`, `.docx`, and `.txt` files up to `25 MB`. Image-only/scanned PDFs without an embedded text layer are rejected with a clear HTTP 400 message (`"Scanned PDFs / OCR are not supported"`).
3. **Remote Tab Audio Only (Decision D1) & No Diarization / Name Filter (Decision D6):**
   - By design (Decision D1), the extension captures Google Meet tab audio (what remote participants say) rather than the local user's microphone, and answers all detected questions without requiring a wake-word/name filter (Decision D6).
4. **Screen-Sharing Visibility (Step 4.7):**
   - Because the floating card is injected into the Google Meet page DOM (inside an isolated Shadow Root), it is invisible to other call participants during normal calls, **unless** the local user shares their entire Google Meet browser tab or entire desktop monitor. Users can drag, minimize, or dismiss the card when presenting.
5. **Nuanced Missing-Fact Questions Overlapping Existing Entities (`ho_33`, `ho_35`):**
   - When a missing-fact question heavily overlaps an existing sentence (e.g., asking *"Who is catering the pizza?"* when the document states *"Refreshment budget for pizza and coffee is 350 dollars"*), a compact 1.5B parameter local model may report the existing `$350` budget fact rather than outputting the strict abstention string—though it never fabricates numbers or names.

---

## 6. Team Contributions (4-Member Team)

As documented in `PROJECT_STATE.md` (Decision D9) and `docs/TEAM_WORKFLOW.md`, the project is structured across four modular ownership areas communicating via `shared/protocol.md`:

| Team Role / Module | Responsibilities & Delivered Components |
|---|---|
| **Member 1 — Chrome Extension Audio Capture & Service Worker** | Manifest V3 setup (`extension/public/manifest.json`), `chrome.tabCapture` lifecycle (`service-worker.ts`), Offscreen document + 16 kHz mono Int16 PCM `AudioWorklet` downsampler with speaker passthrough (`offscreen.ts`, `pcm-worklet-processor.js`), WebSocket binary framing. |
| **Member 2 — Extension UI, Overlay & FastAPI Session Core (Ubuntu Dev Lead)** | Draggable & minimizable Shadow DOM overlay inside Google Meet (`extension/src/content/overlay.ts`), popup document manager & status UI (`extension/src/popup/`), FastAPI server, loopback/origin/token security middleware, and WebSocket session manager (`backend/app/api/`, `backend/app/sessions/`). |
| **Member 3 — Audio VAD, Local Whisper STT, Question Detector & FIFO Queue** | `SpeechBufferVAD` (`800 ms` silence, `12 s` cap, pre-roll), `LocalWhisperSTT` (`faster-whisper base.en` `int8` CPU with RMS AGC and dynamic vocabulary prompt), `UtteranceDeduplicator`, rule-based `QuestionDetector`, and `QuestionQueue` (`backend/app/audio/`, `backend/app/detection/`, `backend/tests/`). |
| **Member 4 — Hybrid RAG Index, Policy Routing, Local LLM & Evaluation** | Page-preserving PDF/DOCX/TXT parser, `HybridRetrievalIndex` (SQLite FTS5 BM25 + ONNX CPU `all-MiniLM-L6-v2` + RRF), 3-way routing policies (`automatic`, `document_only`, `general_only`), follow-up resolution & ambiguity clarification, `LocalOllamaProvider`, synthetic demo datasets, and 20-item dev / 50-item held-out evaluation suites (`backend/app/retrieval/`, `backend/app/providers/`, `evaluation/`, Windows 11 RTX 3060 demo machine). |

---

## 7. Open-Source Credits & Licenses

ContextCue is built exclusively on open-source software and openly licensed local models:
- **Speech-to-Text:** [`faster-whisper`](https://github.com/SYSTRAN/faster-whisper) (MIT License) & [`CTranslate2`](https://github.com/OpenNMT/CTranslate2) (MIT License) using OpenAI Whisper `base.en` weights (MIT License).
- **Semantic Embeddings:** [`sentence-transformers/all-MiniLM-L6-v2`](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) (Apache-2.0 License) executed via [`ONNX Runtime`](https://onnxruntime.ai/) (MIT License) and Hugging Face [`tokenizers`](https://github.com/huggingface/tokenizers) (Apache-2.0 License).
- **Keyword Search:** **SQLite FTS5** (Public Domain, built into Python 3.12 `sqlite3`).
- **Local LLM Inference:** [`Ollama`](https://ollama.com/) (MIT License) running **Qwen2.5-1.5B-Instruct** / **Qwen3-4B** (Apache-2.0 License).
- **Backend & Document Parsing:** [`FastAPI`](https://fastapi.tiangolo.com/) (MIT), [`Uvicorn`](https://www.uvicorn.org/) (BSD-3-Clause), [`Pydantic`](https://docs.pydantic.dev/) (MIT), [`pypdf`](https://pypdf.readthedocs.io/) (BSD-3-Clause), [`pytest`](https://pytest.org/) (MIT).
- **Chrome Extension Build Tooling:** [`TypeScript`](https://www.typescriptlang.org/) (Apache-2.0) and [`Vite`](https://vitejs.dev/) (MIT).
