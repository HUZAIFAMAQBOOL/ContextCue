# PROJECT_STATE.md (living context)

> **AI: update this file after EVERY change.** Keep it short, factual, and current. Only write what is true and tested. Mark anything untested as "NOT TESTED". If you do not know a value, write "UNKNOWN: ask user". Never guess.

**Last updated:** 28 November 2026 (Phase 5 — Steps 5.1 through 5.10 completed and pushed to `https://github.com/HUZAIFAMAQBOOL/ContextCue` on `main` with tag `checkpoint-5.10`: frozen versions in `docs/FROZEN_VERSIONS.md`, 50-item held-out evaluation `48/50` = `96.0%` in `evaluation/held-out/held_out_results.json`, evaluation report in `docs/EVALUATION_REPORT.md`, one-command launchers `start-local.ps1` & `start-local.sh`, operations & recovery guide in `docs/OPERATIONS_AND_RECOVERY.md`, final report & Mermaid architecture diagram in `docs/FINAL_REPORT.md`, and README Section 15 demo rehearsal, backup video guide, buffer-day audit & submission inventory in `docs/DEMO_AND_SUBMISSION_CHECKLIST.md`)
**Last updated by:** Antigravity (Phase 5 Complete & Pushed to GitHub — Steps 5.1–5.10 All Deliverables Ready)

## Current position

- **Current phase / step:** **All Phases (Phases 0–5, up to Step 5.10) COMPLETE & PUSHED TO GITHUB** (`https://github.com/HUZAIFAMAQBOOL/ContextCue`, branch `main`, tag `checkpoint-5.10`; `48/50` = `96.0%` on held-out evaluation set; draggable Google Meet overlay built into `extension/dist`; live backend running on `127.0.0.1:8765`; all reports, checklists, and one-command launchers finalized)
- **Last completed checkpoint tag:** `checkpoint-5.10`
- **Next step:** Ready for live demo rehearsal, backup video recording, and final course submission before 7 December 2026
- **Days remaining until 7 December 2026:** 13 days total; user set a **1-week build deadline** for the Core Local MVP
- **Hours per week available:** 1-week intensive sprint focused strictly on Core Local MVP

## Decisions made (from the user)

| ID | Decision | Answer | Date |
|---|---|---|---|
| D1 | Capture own microphone too? | **DECIDED: Remote Google Meet tab audio only** (participants ask the questions) | 2026-11-24 |
| D2 | Answer model and CPU/GPU placement | **DECIDED:** Develop/test on Person 2's Ubuntu CPU laptop with lightweight model (`qwen2.5:1.5b` or `qwen3:1.7b`); final demo runs locally on friend's Windows 11 HP Victus (RTX 3060 6 GB) with `qwen3:4b` on GPU (via `.env`) | 2026-11-24 |
| D3 | Answer length and overlay look | **DECIDED:** Compact floating Shadow DOM card (status badge, question, 1–3 sentence answer, answer-type badge, collapsible source filename + page, and Pause/Stop/Dismiss/Clear-queue buttons) | 2026-11-24 |
| D4 | PDF/TXT enough, or DOCX needed? | **DECIDED: Text-based PDF, DOCX, and TXT supported** (user requested `.docx` upload support during Step 3.4 testing) | 2026-11-28 |
| D5 | Save meeting history? | **DECIDED: No** (audio and transcripts stay in memory only) | 2026-11-24 |
| D6 | Name filter mandatory? | **DECIDED: No** (answer all detected questions; name filter deferred/disabled for 1-week MVP) | 2026-11-24 |
| D7 | Is 2 seconds a hard requirement? | **DECIDED: Stretch goal ("if it can")**; report honest measured timings on Ubuntu CPU and Victus RTX 3060 | 2026-11-24 |
| D8 | AI coding tool / editor / folder location | **DECIDED:** Antigravity + VS Code on Ubuntu; workspace is `AI Semester Project`; Git repo + branches to be set up later | 2026-11-24 |
| D9 | Team ownership (4 people) | **DECIDED:** Built primarily on Person 2's Ubuntu laptop first; final LLM + demo run on friend's HP Victus (RTX 3060) laptop | 2026-11-24 |
| D10 | What is already built; days remaining | Starting from scratch; **1-week deadline** to complete Core Local MVP (before 7 Dec 2026 submission) | 2026-11-24 |
| D11 | Which API provider(s) to support | **DEFERRED:** Phase 3B cut/deferred for 1-week Core Local MVP (`ENABLE_API_MODE=false`) | 2026-11-24 |
| D12 | API key storage (session only or saved) | **DEFERRED:** Phase 3B cut/deferred for 1-week Core Local MVP | 2026-11-24 |
| D13 | API mode: stretch goal or required for grading | **DECIDED: Stretch goal — deferred** so 100% focus stays on Core Local MVP | 2026-11-24 |
| D14 | API failure: error plus "switch to local" button | **DEFERRED:** Phase 3B cut/deferred for 1-week Core Local MVP | 2026-11-24 |
| D15 | Speech recognition in API mode | **DECIDED: stays local; only text goes to the provider** | 2026-11-21 |
| D16 | When to add API mode | **DECIDED: after the local model works (Phase 3B)**; local stays default (deferred for 1-week MVP) | 2026-11-21 |

## Machine facts (from Phase 0, verified by command output only)

### Person 2 (this laptop — verified 2026-11-24)
- OS: Ubuntu 26.04.1 LTS (Linux 7.0.0-43-generic, x86_64)
- Model: HP EliteBook 840 G8 Notebook PC
- CPU: 11th Gen Intel Core i5-1145G7 @ 2.60 GHz (8 threads)
- RAM: 14 GiB usable (~10 GiB available)
- GPU / VRAM: None (CPU only; `nvidia-smi` not found)
- Free disk space: 48 GB free on mounted NTFS drive (`/run/media/hp/008E0FFC8E0FE94C`), 51 GB free on Linux `/`

### Teammates (Windows 11 — not yet verified on their machines)
- Windows version: UNKNOWN (reported: Windows 11)
- CPU / RAM / GPU / VRAM / Driver / Disk: UNKNOWN (README originally noted HP Victus RTX 3060 6 GB; verify on teammate's machine)

## Installed tools and versions (Person 2 Ubuntu machine — verified 2026-11-24)

| Tool | Installed? | Version |
|---|---|---|
| Git | YES | 2.53.0 |
| Python 3.11 / 3.12 | YES | Python 3.12.16 in `~/venvs/meeting-assistant` (via `uv 0.13.9`; system Python is 3.14.4) |
| Node.js / npm | YES | Node.js `v22.23.5` / npm `10.9.9` (via `nvm 0.40.1` in `~/.nvm`) |
| Ollama | YES | `ollama 0.40.18` (`qwen2.5:1.5b`, `Q4_K_M`, digest `65ec06548149`, running on CPU) |
| Chrome | YES | Google Chrome 158.0.8127.88 (also Chromium 157) |
| Code editor | YES | VS Code 1.146.0 |

## What exists in the project

| Component | Status (NOT STARTED / WRITTEN, NOT TESTED / WORKING, TESTED) | Notes |
|---|---|---|
| Extension: popup | WORKING, TESTED | Step 1.2 `/health` check & session token verified; Step 1.3 capture status added; Step 3.1 document upload, list, checkbox select/deselect, and delete UI with progress & error messages added |
| Extension: service worker | WORKING, TESTED | Step 1.3–1.4 creates backend session (`POST /sessions`), manages `tabCapture` + offscreen WebSocket lifecycle |
| Extension: offscreen audio capture | WORKING, TESTED | Step 1.3–1.4 `offscreen.ts` + `pcm-worklet-processor.js` (speaker passthrough + 16 kHz mono Int16 PCM downsampler over WebSocket verified by user) |
| Extension: overlay | WORKING, TESTED | Step 1.1–1.4 Shadow DOM floating card; Step 2.5–2.7 full state badges (`listening`, `transcribing`, `queued` with wait time, `answering`, `paused`, `error`), `Pause/Resume`, `Stop`, `Dismiss`, `Clear queue` buttons, and disconnect/model-not-ready failure handling; Step 3.6 clickable `Policy: Auto / Doc-only / Gen-only` button; Step 3.8 collapsible source file, page, and multi-passage excerpt (`collapsed by default`, expands on click) |
| Backend: FastAPI + /health | WORKING, TESTED | Step 1.2 FastAPI on `127.0.0.1:8765` (`/health`, `/auth/verify`, origin & session-token check) verified by user |
| Backend: WebSocket audio | WORKING, TESTED | Step 1.4 `POST/GET/DELETE /sessions` and `WS /sessions/{id}/stream` verified live in Chrome by user |
| Backend: VAD + speech-to-text | WORKING, TESTED | Step 1.5 `faster-whisper` (`base.en`, CPU `int8`) benchmarked (611 ms for 3.0 s audio); Step 2.1 & 2.2 `SpeechBufferVAD` (800 ms end-of-utterance silence, 400 ms min speech, 15s max cap, 1-frame pre-roll) + `UtteranceDeduplicator` tested (`11 passed`) |
| Backend: question detector | WORKING, TESTED | Step 2.3 `QuestionDetector` in `backend/app/detection/detector.py` evaluated on `evaluation/dev/dev_questions.json` (`n=20`: `TP=14, TN=6, FP=0, FN=0`, `100.0%` precision/recall, 0 failures) |
| Backend: FIFO queue | WORKING, TESTED | Step 2.4 `QuestionQueue` in `backend/app/detection/queue.py` (1 active job, max 5 pending, unique `question_id`, `wait_ms`, `transcript_snapshot`, overflow warning, `cancel_all()` on Stop; 3/3 pytest passing) |
| Backend: document ingestion | WORKING, TESTED | Step 1.8 `pypdf==7.1.1` page-preserving PDF & TXT parser (`backend/app/retrieval/parser.py`); Step 3.1 `DocumentStore` (`backend/app/retrieval/store.py`) + `GET/POST/PATCH/DELETE /documents` endpoints; Step 3.3 collections & file versioning (`v1 -> v2`, `.local_docs/` persistence, full chunk/embedding purge on replace or delete verified by `test_collections_versions.py`) |
| Backend: retrieval (FTS5 + embeddings) | WORKING, TESTED | Step 3.2 `HybridRetrievalIndex` in `backend/app/retrieval/index.py` (wrapped-line paragraph merging + quote-attribution grouping + ONNX CPU `all-MiniLM-L6-v2` 384-dim embeddings + SQLite FTS5 BM25 keyword search + Reciprocal Rank Fusion `k=60`, wired into live WebSocket `ws.py`; verified by `test_retrieval_hybrid.py` and live spoken query on user's 41-page PDF) |
| Backend: local model answers | WORKING, TESTED | Step 1.7 `LocalOllamaProvider` + `POST /ask` + `<think>` stripper verified (`1,646 ms` cold / `1,041 ms` warm median on CPU); Step 2.5 wired into live WebSocket queue worker with rolling transcript context |
| Backend: routing policies | WORKING, TESTED | Step 3.4 `document_only` & `general_only`; Step 3.5 `select_source_excerpt_fast_path` (`source_excerpt`) & grounded LLM answers (`document_answer`); Step 3.6 3-way `automatic` routing + clickable overlay policy switch; Step 3.7 `resolve_followup_or_detect_ambiguity` (`clarification` + rolling transcript follow-up resolution); Step 3.9 conflicts, stale dates, absent facts, paraphrased numbers & scanned-PDF handling verified (`test_routing_policies.py`) |
| Backend: answer-provider interface | WORKING, TESTED | Step 1.7 `AnswerProvider` ABC in `backend/app/providers/base.py` verified |
| Backend: API-key provider (Phase 3B, after local works) | NOT STARTED | Deferred for 1-week Core Local MVP (`ENABLE_API_MODE=false`) |
| Extension: mode switch and key field (Phase 3B) | NOT STARTED | Deferred for 1-week Core Local MVP |
| Evaluation sets (development / held-out) | WORKING, TESTED | Step 1.9 `evaluation/dev/dev_questions.json` (20 core items + Step 3.9 `phase3_extended_checks`: 6 items for paraphrased numbers, absent facts, stale dates, and conflicting documents) and `evaluation/held-out/held_out_questions.json` (50 items, run once in Step 5.2 -> `48/50` = `96.0%` in `evaluation/held-out/held_out_results.json`) + `demo-data/` (`winter_event_plan.pdf`, `spring_hackathon_plan.txt`) |
| Launcher script | WORKING, TESTED | Step 5.4 `start-local.ps1` (Windows 11 PowerShell) and `start-local.sh` (Ubuntu Linux Bash) in repo root and `scripts/` |

## Measurements (real numbers only; write who ran them and when)

Local mode and API mode are always recorded in **separate rows**.

| Measurement | Value | Conditions | Date |
|---|---|---|---|
| Step 1.5 STT model load (cold HF download + init) | 130,433 ms (first-time HF download); warm init ~350 ms | `faster-whisper 1.2.1` (`base.en`, `device=cpu`, `compute_type=int8`, 4 threads) on Person 2 Ubuntu i5-1145G7 | 2026-11-24 |
| Step 1.5 STT inference latency (3.0 s 16 kHz PCM window) | **611 ms** for **3.00 s** audio (~4.9x faster than real-time) | `faster-whisper 1.2.1` (`base.en`, CPU `int8`, `beam_size=1`) on Person 2 Ubuntu i5-1145G7 | 2026-11-24 |
| Step 1.7 Ollama local answer latency (warm CPU) | **1,646 ms** (1 sentence, 0 thinking tokens) | `ollama 0.40.18`, `qwen2.5:1.5b` (`Q4_K_M`, digest `65ec06548149`, `placement=cpu`) on Person 2 Ubuntu i5-1145G7 for *"What is a relational database?"* | 2026-11-24 |
| Step 1.10 Combined Load Test (STT + PDF + Ollama concurrently on CPU) | **STT median: 586 ms** (`[566, 586, 586] ms`); **Ollama median: 1,041 ms** (`[2691, 1041, 708] ms`); **Backend peak RSS: 399.4 MB**; **System RAM available: 8.75 GiB** (`8,965,704 kB`) | `faster-whisper base.en` (`int8` CPU) + `pypdf` + `ollama qwen2.5:1.5b` (`Q4_K_M` CPU) running together on Person 2 Ubuntu i5-1145G7 | 2026-11-24 |
| Step 2.3 Question Detector Evaluation (20-item development set) | **Precision: 100.0% (`14/14`)**; **Recall: 100.0% (`14/14`)**; **TN: `6/6`**, **FP: `0`**, **FN: `0`** (both with and without trailing `?`/`.` punctuation) | `QuestionDetector` evaluated on `evaluation/dev/dev_questions.json` (`n=20`: 14 questions/requests, 6 statements/name-mentions) via `pytest` | 2026-11-24 |
| Step 2.9 Phase 2 Exit Checks (10 general questions, 10 non-questions, 2 queued questions, Stop mid-generation, delay from actual end of question) | **General questions answered: `10/10` (`100%`)**; **False triggers on 10 non-questions: `0/10` (`0%`)**; **2 queued questions: `2/2` FIFO (`Q1 gen=505 ms`, `Q2 wait=543 ms, gen=1,140 ms`)**; **Stop mid-generation leaked answers: `0`**; **End-of-question delay breakdown:** `800 ms` VAD end-silence + `1,569 ms` median full-window STT (`min=479 ms, max=1,676 ms`; `~586 ms` with Silero VAD trimming) + `920 ms` median Ollama `qwen2.5:1.5b` CPU generation (`min=482 ms, max=1,453 ms`) = **`3,264 ms` median total delay from actual speech end (`min=2,198 ms, max=3,929 ms`; `1,790 ms` median when Silero VAD trims silence)** | Full WebSocket stream (`WS /sessions/{id}/stream`) + `SpeechBufferVAD` (`800 ms` silence) + `faster-whisper base.en` (`int8` CPU) + `QuestionDetector` + `QuestionQueue` + `LocalOllamaProvider` (`qwen2.5:1.5b` CPU) in `backend/tests/test_phase2_exit.py` on Person 2 Ubuntu i5-1145G7 | 2026-11-24 |
| Step 4.1–4.3 Realistic 12-Turn Multi-Participant Meeting & Per-Stage Latency Distribution (median & p95 + Excerpt Fast-Path Before/After) | **Questions answered: `8/8` (`100%`)**; **Non-questions ignored: `4/4` (`0` false triggers)**; **Stage 1 (`eos_wait`):** `median=800 ms, p95=800 ms`; **Stage 2 (`stt` faster-whisper `base.en` int8):** `min=982 ms, median=1,174 ms, p95=1,350 ms`; **Stage 3 (`queue_wait` uncontested):** `median=1 ms, p95=2 ms`; **Stage 4 (`retrieval` FTS5+ONNX RRF):** `min=0 ms, median=12 ms, p95=19 ms`; **Stage 5 (`generation`):** **Step 4.3 Source-Excerpt Fast Path (`source_excerpt`): `median=14 ms` (`10–19 ms`, total from speech end `1,900–2,021 ms`)** vs **Grounded LLM (`document_answer`, up to 160 tokens on CPU): `median=4,356 ms, p95=8,506 ms`** vs **General LLM (`qwen2.5:1.5b` CPU): `median=4,563 ms, p95=6,158 ms`**; **Stage 6 (`total_from_speech_end` across all 8 mixed questions):** `min=1,900 ms, median=5,835 ms, p95=10,488 ms` | 12-turn realistic meeting simulation in `backend/tests/test_phase4_reliability.py` with `winter_event_plan.pdf` + `spring_hackathon_plan.txt` on Person 2 Ubuntu i5-1145G7 (CPU-only) | 2026-11-28 |
| Step 5.2 Held-Out Evaluation Set (50 untouched items in `evaluation/held-out/held_out_questions.json`, run once) | **Overall pass rate: `48/50` (`96.0%`)**; **Question detection:** `TP=40/40, TN=10/10, FP=0, FN=0` (**Precision: `100.0%`, Recall: `100.0%`**); **Direct document facts (`ho_01..ho_10`):** `10/10` (`100%` factual accuracy & `10/10` exact file+page citation); **Paraphrased document facts (`ho_11..ho_20`):** `10/10` (`100%` factual accuracy & `10/10` exact file+page citation); **General knowledge (`ho_21..ho_30`):** `10/10` (`100%` routed to `mode="general"` with `sources=[]`); **Ambiguous follow-ups (`ho_37..ho_40`):** `4/4` (`100%` routed to `mode="clarification"`); **Non-questions (`ho_41..ho_50`):** `10/10` (`100%` ignored, `0` false triggers); **Missing facts (`ho_31..ho_36`):** `4/6` (`66.7%` strict `mode="abstain"`, `0` fabricated private numbers; `ho_33` cited the real $350 pizza budget instead of abstaining on who caters it, and `ho_35` returned the excerpt `"Safety coordinator: Sara Ahmed."` without inventing a phone number); **Held-out latency (`n=40` questions):** Retrieval `median=10 ms, p95=16 ms`; CPU LLM generation `median=4,340 ms, p95=6,459 ms`; Fast-path excerpt `7 ms` | `scripts/run_held_out_eval.py` against `evaluation/held-out/held_out_questions.json` (`winter_event_plan.pdf` + `spring_hackathon_plan.txt`, `policy="automatic"`, `qwen2.5:1.5b` on Person 2 Ubuntu i5-1145G7 CPU); raw output in `evaluation/held-out/held_out_results.json` | 2026-11-28 |

## Pinned versions and model identifiers (fill in at the end of Phase 1; freeze in Phase 5)

- Answer model name, quantization, digest: `qwen2.5:1.5b` (`Q4_K_M`, digest `65ec06548149`, Ollama `0.40.18` on Ubuntu CPU; final demo on Victus RTX 3060 will also benchmark `qwen3:4b`)
- Speech model: `Systran/faster-whisper-base.en` (`STT_MODEL=base.en`, `faster-whisper==1.2.1`, `ctranslate2==4.9.1`, `onnxruntime==1.32.0`, `av==19.0.2`, `numpy==2.5.5`, `device=cpu`, `compute_type=int8`, `beam_size=2`, RMS AGC + dynamic document vocabulary `initial_prompt`; `distil-small.en` also cached locally)
- Embedding model: `sentence-transformers/all-MiniLM-L6-v2` (`onnx/model.onnx` + `tokenizer.json`, snapshot `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`, 384-dim L2-normalized mean-pooled embeddings via `onnxruntime==1.32.0` + `tokenizers==0.23.3` on `CPUExecutionProvider`)
- Key package versions: `fastapi==0.165.0`, `uvicorn==0.54.0`, `pydantic==2.14.4`, `httpx==0.28.1`, `pypdf==7.1.1`, `pytest==9.2.0`

## Known problems / open questions

- (none yet)

## Rules reminder for the AI

Ask instead of assuming. One step at a time. After each change: update this file, add to `CHANGES.md`, commit, tag. No invented numbers. No destructive commands without asking.
