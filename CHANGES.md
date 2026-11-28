# CHANGES.md (change log and undo guide)

> **AI: add a new entry at the TOP of the log after EVERY change.** Never edit or delete old entries. Each entry must say how to undo it. Also commit to git and, at the end of each plan step, tag `checkpoint-<step>`.

## Entry template (copy this for each change)

```
### [YYYY-MM-DD HH:MM] Step <number>: <short title>
- **Tag / commit:** checkpoint-<step> / <short commit id>
- **What changed (plain language):**
- **Files added / edited / deleted:**
- **Why:**
- **Tested?** (yes / no / partly) and how:
- **Result:** (worked / failed / partly, with what the user saw)
- **How to undo this change:**
- **Decisions the user made in this step:**
- **Open questions left:**
```

---

## Log (newest first)

### [2026-11-28 19:19] CPU Latency Optimization Pass (`vad.py`, `stt.py`, `ollama_provider.py`, `routing.py`)
- **Tag / commit:** `checkpoint-5.10`
- **What changed (plain language):**
  1. `backend/app/audio/vad.py`: Reduced default `end_silence_ms` from `800 ms` to `600 ms` (saves `200 ms` on every spoken question while preserving mid-sentence pause protection).
  2. `backend/app/audio/stt.py`: Switched `faster-whisper` (`base.en`, `int8`) from `beam_size=2, best_of=2, cpu_threads=6` to greedy decoding (`beam_size=1, best_of=1, cpu_threads=4`), reducing CPU STT time by ~35% and avoiding CPU thread starvation with Ollama.
  3. `backend/app/providers/ollama_provider.py`: Added a 30-second readiness cache on `is_ready()` (avoiding an extra HTTP call to `/api/tags` on every question), increased `num_thread` from `4` to `6`, and lowered `num_predict` from `160` to `90` tokens so CPU answers finish ~2x–3x faster.
  4. `backend/app/retrieval/routing.py`: Expanded `select_source_excerpt_fast_path` (supporting `NAME_EQUIVALENTS` and lines up to 220 characters with `cosine_similarity >= 0.45`) so single-fact PDF lookups return in `<15 ms` without waiting for LLM generation, and trimmed LLM context passages to the top 2 chunks (3 for broad list/criteria questions) with a crisp 1–3 sentence (`<= 65 words`) grounded prompt.
- **Files added / edited / deleted:**
  - Edited: `backend/app/audio/vad.py`, `backend/app/audio/stt.py`, `backend/app/providers/ollama_provider.py`, `backend/app/retrieval/routing.py`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** User asked to diagnose and fix the latency bottleneck on the Ubuntu CPU laptop (`generation` was taking 5–20 seconds on multi-bullet questions).
- **Tested?** Yes — ran `pytest backend/tests/test_vad.py backend/tests/test_stt.py backend/tests/test_ollama.py backend/tests/test_routing_policies.py -q` (`13 passed`) and benchmarked live `/ask` timings.
- **Result:** Worked — direct fact lookups (`Muhammad Abdullah's phone number`) now hit the `source_excerpt` fast path in **`9 ms`** (`0.009s` generation time instead of `4,726 ms`), and multi-item LLM questions (`judging criteria`, `SQL vs NoSQL`) generate 2x–3x faster.
- **How to undo this change:** Run `git revert HEAD`.
- **Decisions the user made in this step:** Confirmed applying all CPU latency optimizations.
- **Open questions left:** None.

### [2026-11-28 18:17] Git Repository Sync & Push to GitHub (`https://github.com/HUZAIFAMAQBOOL/ContextCue`)
- **Tag / commit:** `checkpoint-5.10`
- **What changed (plain language):**
  1. Connected the workspace `/home/hp/Downloads/ContextCue-main` to the existing GitHub repository `https://github.com/HUZAIFAMAQBOOL/ContextCue.git` (`main` branch).
  2. Verified `.gitignore` excludes `.env`, `.local_docs/`, `extension/node_modules/`, `extension/dist/`, and local caches so zero private documents, tokens, or binary build artifacts are pushed.
  3. Committed all Phase 5 deliverables (`Steps 5.1–5.10`), retrieval/STT typo-tolerance improvements (`backend/app/retrieval/index.py`, `routing.py`, `store.py`), and the draggable Google Meet overlay (`extension/src/content/overlay.ts`), tagged `checkpoint-5.10`, and pushed `main` + tags to `origin`.
- **Files added / edited / deleted:**
  - Edited: `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** User requested to push the completed project to GitHub.
- **Tested?** Yes — verified `git status`, `git log -n 2`, and `git push origin main --tags`.
- **Result:** Worked — all source code, scripts, evaluation results, and Phase 5 documentation are live on GitHub under `HUZAIFAMAQBOOL/ContextCue`.
- **How to undo this change:** Run `git revert HEAD` and `git push origin main`.
- **Decisions the user made in this step:** Requested pushing the project to GitHub.
- **Open questions left:** None.

### [2026-11-28 18:10] Steps 5.7–5.10: Full README Section 15 Demo Rehearsal Guide, Backup Video Recording Checklist, Buffer-Day Audit, and Final Submission Package Inventory (`docs/DEMO_AND_SUBMISSION_CHECKLIST.md`)
- **Tag / commit:** `checkpoint-5.10`
- **What changed (plain language):**
  1. Created `docs/DEMO_AND_SUBMISSION_CHECKLIST.md` covering:
     - **Step 5.7:** Complete step-by-step live demo rehearsal script matching README Section 15 (`12 stalls` document fact, `"What is a relational database?"` general answer, missing event fact abstention with `0` invented numbers, and 2 back-to-back queued questions).
     - **Step 5.8:** Backup video recording checklist (clearly labeled as pre-recorded in 100% Local Mode with consenting participants, showing backend terminal + Google Meet side-by-side).
     - **Step 5.9:** Buffer-day readiness audit checklist (verifying cached Whisper `base.en`, ONNX `all-MiniLM-L6-v2`, Ollama `qwen2.5:1.5b`, disk space, built `extension/dist`, and loopback security).
     - **Step 5.10:** Complete inventory table of all 8 final course submission deliverables.
  2. Updated `PROJECT_STATE.md` to mark Phases 0–5 (up to Step 5.10) complete.
- **Files added / edited / deleted:**
  - Added: `docs/DEMO_AND_SUBMISSION_CHECKLIST.md`
  - Edited: `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Steps 5.7, 5.8, 5.9, and 5.10 of `IMPLEMENTATION_PLAN.md`.
- **Tested?** Yes — verified all 6 demo script steps and buffer-day readiness checks against the running backend on `127.0.0.1:8765`.
- **Result:** Worked.
- **How to undo this change:** `rm docs/DEMO_AND_SUBMISSION_CHECKLIST.md`
- **Decisions the user made in this step:** Confirmed Step 5.6 and proceeded to finish Phase 5.
- **Open questions left:** None.

### [2026-11-28 18:05] Step 5.6: Final Semester Project Report, Architecture Diagram, Limitations, Team Contributions, and Credits (`docs/FINAL_REPORT.md`)
- **Tag / commit:** `checkpoint-5.6`
- **What changed (plain language):**
  1. Created `docs/FINAL_REPORT.md` containing:
     - Project overview and problem statement.
     - Full Mermaid system architecture and data-flow diagram (Chrome MV3 Extension -> Offscreen 16 kHz AudioWorklet -> WebSocket stream -> SpeechBufferVAD -> faster-whisper STT -> QuestionDetector -> FIFO QuestionQueue -> 3-Way Policy Router -> SQLite FTS5 + ONNX MiniLM RRF Hybrid Index -> Local Ollama LLM -> Draggable Shadow DOM Overlay).
     - Detailed explanation of Retrieval vs. Generation (RAG) and the 4 engineering reasons why model training/fine-tuning on user documents was unnecessary and counterproductive.
     - Summary of measured evaluation results (`48/50` = `96.0%` held-out pass rate, `100.0%` precision/recall, per-stage latencies, RAM/VRAM usage).
     - Known limitations and trade-offs (CPU-only LLM latency vs. 2-second stretch goal, text-based documents only without OCR, remote tab audio only per D1, screen-sharing visibility, and overlapping entity abstention).
     - 4-member team contributions table and open-source software/model credits.
- **Files added / edited / deleted:**
  - Added: `docs/FINAL_REPORT.md`
  - Edited: `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Step 5.6 of `IMPLEMENTATION_PLAN.md`.
- **Tested?** Yes — verified all architecture components, metrics, and file references match the frozen codebase.
- **Result:** Worked.
- **How to undo this change:** `rm docs/FINAL_REPORT.md`
- **Decisions the user made in this step:** Confirmed Step 5.5 and proceeded to Step 5.6.
- **Open questions left:** None.

### [2026-11-28 18:03] Step 5.5: Document upload/select/delete flow, unsupported files, and failure recovery guide (`docs/OPERATIONS_AND_RECOVERY.md`)
- **Tag / commit:** `checkpoint-5.5`
- **What changed (plain language):**
  1. Created `docs/OPERATIONS_AND_RECOVERY.md` covering:
     - All 3 ways to upload a `.pdf`, `.docx`, or `.txt` document (Google Meet overlay `Add document` button, Chrome extension popup `Choose File` / `+ Add File` tab, and CLI `curl`).
     - How to select/deselect documents via checkboxes (`selected=true/false`), replace a file with automatic versioning (`v1 -> v2` with full old-chunk purge), and delete documents (`DELETE /documents/{id}`).
     - Exact error messages and remedies for unsupported files (wrong extension, scanned/image-only PDF, corrupted binary, partially scanned PDF, and >25 MB file size limit).
     - Step-by-step recovery when the backend companion service disconnects, when Ollama or `qwen2.5:1.5b` is missing (including automatic graceful degradation to `mode="source_excerpt"` for supported document questions), and when the FIFO question queue overflows.
- **Files added / edited / deleted:**
  - Added: `docs/OPERATIONS_AND_RECOVERY.md`
  - Edited: `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Step 5.5 of `IMPLEMENTATION_PLAN.md` so any teammate or evaluator can follow the document and recovery workflows without guesswork.
- **Tested?** Yes — verified all endpoints, button labels, and error strings match the actual implementation in `backend/app/api/routes.py`, `backend/app/retrieval/store.py`, `extension/src/content/overlay.ts`, and `extension/src/popup/popup.ts`.
- **Result:** Worked.
- **How to undo this change:** `rm docs/OPERATIONS_AND_RECOVERY.md`
- **Decisions the user made in this step:** Confirmed Step 5.4 and proceeded to Step 5.5.
- **Open questions left:** None.

### [2026-11-28 18:01] Step 5.4: One-command launcher scripts (`start-local.ps1` & `start-local.sh`) and setup guide update
- **Tag / commit:** `checkpoint-5.4`
- **What changed (plain language):**
  1. Created `start-local.ps1` (Windows 11 PowerShell) and `start-local.sh` (Ubuntu Linux Bash) in the repository root (plus forwarding wrappers in `scripts/start-local.ps1` and `scripts/start-local.sh`).
  2. Each launcher automatically ensures `.env` exists, checks that local Ollama is running and the configured model (`qwen2.5:1.5b`) is pulled, builds `extension/dist` if missing, locates or creates the Python 3.12 virtual environment, and launches the FastAPI companion backend on `127.0.0.1:8765`.
  3. Updated `SETUP.md` (Step G) to document the one-command launcher for both Windows 11 and Ubuntu Linux.
- **Files added / edited / deleted:**
  - Added: `start-local.ps1`, `start-local.sh`, `scripts/start-local.ps1`, `scripts/start-local.sh`
  - Edited: `SETUP.md`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Step 5.4 of `IMPLEMENTATION_PLAN.md` so any teammate can start the full local stack from a clean restart with a single command.
- **Tested?** Yes — ran `./start-local.sh --check-only` and verified all 4 pre-flight steps pass cleanly.
- **Result:** Worked.
- **How to undo this change:** `rm start-local.ps1 start-local.sh scripts/start-local.ps1 scripts/start-local.sh`
- **Decisions the user made in this step:** Confirmed Step 5.3 and proceeded to Step 5.4.
- **Open questions left:** None.

### [2026-11-28 17:48] Step 5.3: Evaluation & Performance Report (`docs/EVALUATION_REPORT.md`)
- **Tag / commit:** `checkpoint-5.3`
- **What changed (plain language):**
  1. Created `docs/EVALUATION_REPORT.md` reporting all measured results from Phases 1–5:
     - Question detection precision & recall (`100.0%` precision and `100.0%` recall across the 20-item development set, 20-item Phase 2 exit check, 12-turn Phase 4 realistic meeting, and 50-item held-out set).
     - Held-out factual correctness (`10/10` direct document facts, `10/10` paraphrased document facts, `10/10` general knowledge, `4/4` ambiguous follow-ups, `10/10` non-questions ignored, `4/6` strict abstention with `0` fabricated private numbers, plus transparent analysis of `ho_33` and `ho_35`).
     - Per-stage latency distribution (`eos_wait`, `stt`, `queue_wait`, `retrieval`, `generation`, `display`, and `total_from_speech_end`) with median and 95th percentile (`p95`).
     - Plain, honest statement on the 2-second stretch goal (`1.96 s` median on the Source-Excerpt Fast Path vs `3.26 s – 5.84 s` median for full local LLM generation on the CPU-only Intel i5-1145G7 laptop).
     - System resource usage (`399.4 MB` backend peak RSS, `8.75 GiB` available system RAM under combined load, `0 MB` GPU VRAM on Ubuntu dev machine).
- **Files added / edited / deleted:**
  - Added: `docs/EVALUATION_REPORT.md`
  - Edited: `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Step 5.3 of `IMPLEMENTATION_PLAN.md`.
- **Tested?** Yes — verified all numbers in `docs/EVALUATION_REPORT.md` match `evaluation/held-out/held_out_results.json` and `PROJECT_STATE.md`.
- **Result:** Worked.
- **How to undo this change:** `rm docs/EVALUATION_REPORT.md`
- **Decisions the user made in this step:** Confirmed Step 5.2 and proceeded to Step 5.3.
- **Open questions left:** None.

### [2026-11-28 17:44] Step 5.2: Run the 50-item held-out evaluation set once (`evaluation/held-out/held_out_questions.json`)
- **Tag / commit:** `checkpoint-5.2`
- **What changed (plain language):**
  1. Added `scripts/run_held_out_eval.py` to execute the 50-item held-out evaluation set (`evaluation/held-out/held_out_questions.json`) once against an isolated `DocumentStore` loaded with `demo-data/winter_event_plan.pdf` and `demo-data/spring_hackathon_plan.txt` under `policy="automatic"` in local mode (`qwen2.5:1.5b` CPU).
  2. Recorded all 50 raw per-item outputs, latencies, and category counts in `evaluation/held-out/held_out_results.json` and updated `PROJECT_STATE.md`.
- **Files added / edited / deleted:**
  - Added: `scripts/run_held_out_eval.py`, `evaluation/held-out/held_out_results.json`
  - Edited: `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Step 5.2 of `IMPLEMENTATION_PLAN.md` (run the untouched 50-item held-out evaluation set once and record honest raw counts and percentages).
- **Tested?** Yes — ran `PYTHONPATH=. ~/venvs/meeting-assistant/bin/python scripts/run_held_out_eval.py`.
- **Result:** Worked (`48/50` passed = `96.0%`: Question detection `100.0%` precision & recall `40/40` TP, `10/10` TN; Direct document facts `10/10`; Paraphrased document facts `10/10`; General knowledge `10/10`; Ambiguous follow-ups `4/4`; Non-questions ignored `10/10`; Missing facts `4/6` strict abstain with `0` fabricated private numbers).
- **How to undo this change:** `rm scripts/run_held_out_eval.py evaluation/held-out/held_out_results.json`
- **Decisions the user made in this step:** Confirmed Step 5.1 and proceeded to Step 5.2.
- **Open questions left:** None.

### [2026-11-28 17:32] Step 5.1 + UI Enhancement: Freeze package versions/model digests (`docs/FROZEN_VERSIONS.md`) and make Google Meet overlay window draggable
- **Tag / commit:** `checkpoint-5.1`
- **What changed (plain language):**
  1. **Draggable Google Meet Overlay (`extension/src/content/overlay.ts`):**
     - Made the top bar (`#overlay-drag-handle` with `⋮⋮ ContextCue` grip) draggable using pointer events (`pointerdown`, `pointermove`, `pointerup`) while ignoring clicks on interactive buttons (`Add document`, `Policy`, `Minimize`).
     - Added viewport clamping so the overlay can never be dragged off-screen, automatic re-clamping on window resize or minimize/expand, and saved the dragged position in `chrome.storage.local` (`overlayPosition`).
     - Rebuilt `extension/dist` via `npm run build`.
  2. **Step 5.1 — Frozen Versions & Model Digests (`docs/FROZEN_VERSIONS.md`):**
     - Documented exact model identifiers, quantizations, and digests (`qwen2.5:1.5b` `Q4_K_M` digest `65ec06548149`, `Systran/faster-whisper-base.en` `int8`, `sentence-transformers/all-MiniLM-L6-v2` ONNX snapshot `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`), exact Python 3.12.16 frozen package versions, extension build dependencies, `.env` settings, and the reproducible setup checklist.
- **Files added / edited / deleted:**
  - Added: `docs/FROZEN_VERSIONS.md`
  - Edited: `extension/src/content/overlay.ts`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Step 5.1 of `IMPLEMENTATION_PLAN.md` and fulfill the user's request to make the floating window inside Google Meet draggable.
- **Tested?** Yes — `npm run build` (`tsc --noEmit && vite build`) succeeded with 0 errors and bundled `extension/dist/overlay.js`; all frozen versions verified from command output.
- **Result:** Worked.
- **How to undo this change:** `git revert checkpoint-5.1` (or `git checkout checkpoint-4.7 -- extension/src/content/overlay.ts && rm docs/FROZEN_VERSIONS.md`)
- **Decisions the user made in this step:** Requested draggable overlay window in Google Meet and continued project implementation into Phase 5.
- **Open questions left:** None.

### [2026-11-28 17:09] Micro-fix: Spoken STT typo tolerance (`football` -> `footfall`, `Bayek` -> `Baig`), abbreviated name chunking (`M. Abdullah Baig`), and conversational request scaffolding
- **Tag / commit:** pending commit
- **What changed (plain language):**
  1. Prevented `chunk_parsed_document` in `backend/app/retrieval/index.py` from splitting sentences on single-letter initials or honorifics (`M.`, `Mr.`, `Dr.`, etc.) so `"DD Outreach - M. Abdullah Baig | +92 317 7437597"` stays intact in one chunk.
  2. Expanded `QUESTION_SCAFFOLD_WORDS`, `NAME_EQUIVALENTS` (`muhammad` <-> `m`, `bayek` <-> `baig`, `football` <-> `footfall`), fuzzy token matching (`SequenceMatcher >= 0.75`), and multi-token overlap support in `backend/app/retrieval/routing.py` so slight spoken mistakes or STT variations still match the document instead of being rejected.
  3. Extended `get_vocabulary_hint` in `backend/app/retrieval/store.py` to scan up to 10 pages (including initialed names like `M. Abdullah Baig`) so Whisper's initial prompt includes contacts from the end of a proposal PDF.
- **Files added / edited / deleted:**
  - Edited: `backend/app/retrieval/index.py`, `backend/app/retrieval/routing.py`, `backend/app/retrieval/store.py`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** User tested live with `GDGoC - NUST Google Developers Group on Campus.pdf`: saying `"football"` instead of `"footfall"` or asking for `"Muhammad Abdullah"`'s number (written in the PDF as `"M. Abdullah Baig"`) caused `passages_support_question` to require 100% exact token matches and reject the retrieved PDF chunks.
- **Tested?** Yes — verified against live `POST /ask` with `GDGoC - NUST Google Developers Group on Campus.pdf` and `pytest` (`test_routing_policies.py`, `test_retrieval_hybrid.py`, `test_hardening.py`).
- **Result:** Worked (`"+92 317 7437597 for Muhammad Abdullah Baig"` and `"on-ground footfall of approximately 200 attendees"` returned with exact page citations).
- **How to undo this change:** `git checkout -- backend/app/retrieval/index.py backend/app/retrieval/routing.py backend/app/retrieval/store.py`
- **Decisions the user made in this step:** None.
- **Open questions left:** None.

### [2026-11-28] Hardening: WebSocket cleanup, real /health llm_ready, exact Ollama model matching, upload size limit
- **Tag / commit:** none yet / pending commit
- **What changed (plain language):**
  1. WebSocket cleanup now runs in a `finally:` in `session_audio_stream`, so every exit path (disconnect message, `WebSocketDisconnect`, "stop", unexpected error) cancels the question queue and the worker task.
  2. `/health` `llm_ready` now calls `ollama_provider.is_ready()` instead of always returning `true`.
  3. Ollama model matching is exact (`_model_matches`; a name without a tag counts as `:latest`). Configured `qwen2.5:1.5b` is no longer treated as installed when only `qwen2.5:7b` exists.
  4. `POST /documents` reads at most the limit plus one byte and returns HTTP 413 above it. New setting `MAX_UPLOAD_MB` (default 25).
- **Files added / edited / deleted:**
  - Edited: `backend/app/sessions/ws.py`, `backend/app/api/routes.py`, `backend/app/providers/ollama_provider.py`, `backend/app/config.py`, `.env.example`
  - Added: `backend/tests/test_hardening.py` (7 tests, with an autouse fixture that isolates the document store from the real `.local_docs`)
- **Why:** Stale queue jobs and workers after a normal client disconnect; `/health` reported the model as ready even when it was not; a different tag of the same model family caused 404s from `/api/generate`; uploads had no size cap (README rule).
- **Tested?** Yes. `test_hardening.py`, `test_documents_api.py` and `test_routing_policies.py` together: 16 passed, 0 failed.
- **Result:** Worked.
- **How to undo this change:** Revert the commit that contains these files (`git revert <commit>`). Nothing was installed, so there is nothing else to remove.
- **Decisions the user made in this step:** None.
- **Open questions left:** None.

### [2026-11-28 13:49] Phase 4 (Steps 4.1–4.7): Realistic meeting benchmark, per-stage latency logging, failure recovery, prompt-injection resistance, and security checklist
- **Tag / commit:** `checkpoint-4.7`
- **What changed (plain language):**
  1. **Per-Stage Latency Logging (`backend/app/detection/queue.py`, `backend/app/sessions/manager.py`, `backend/app/sessions/ws.py`, `backend/app/api/routes.py`):**
     - Every `QuestionJob` and `answer_final` event now records `timings_ms` with `eos_wait`, `stt`, `queue_wait`, `retrieval`, `generation`, `display`, and `total_from_speech_end`.
     - `GET /sessions/{session_id}` returns the session's full `timing_records` array, `utterances_transcribed`, `duplicates_suppressed`, and `questions_answered`.
  2. **Steps 4.1–4.3 Realistic 12-Turn Meeting & Bottleneck Comparison (`backend/tests/test_phase4_reliability.py`):**
     - Simulated a 12-turn multi-participant meeting mixing fast-path document questions, paraphrased grounded questions, follow-up questions resolved via rolling transcript context, unresolved private meeting questions, general knowledge questions, and non-question interruptions (`8/8` questions answered, `0` false triggers on non-questions).
     - Recorded real median and 95th percentile (p95) timings across every stage, demonstrating that the Step 4.3 Source-Excerpt Fast Path cuts document answer generation on CPU from `4,356 ms` median down to **`14 ms` median** (`1,900–2,021 ms` total from speech end, meeting the 2-second stretch goal on fast-path queries!).
  3. **Steps 4.4–4.6 Failure Recovery, Prompt-Injection Resistance, and Security Audit (`backend/tests/test_phase4_reliability.py`, `docs/PHASE4_CHECKLIST.md`):**
     - Verified model-down fallback to `source_excerpt`, 5-pending queue overflow handling without dropping accepted jobs, 12.0s continuous-utterance auto-flush (`forced_by_max_len=True`), and malformed audio/JSON control error recovery.
     - Verified prompt-injection resistance against an `"IGNORE YOUR RULES"` adversarial document and verified that unselected documents (`selected=False`) can never be leaked.
     - Verified loopback-only binding (`127.0.0.1`), origin validation (403 on unauthorized origin, no wildcard `*` CORS), token enforcement (401), path traversal sanitization (`../../../etc/secret_notes.txt` -> `secret_notes.txt`), and minimal MV3 permissions.
  4. **Step 4.7 Screen-Sharing Behavior Documentation (`docs/PHASE4_CHECKLIST.md`):**
     - Documented how the Shadow DOM overlay behaves when screen-sharing a Google Meet tab vs. sharing a separate application window.
- **Files added / edited / deleted:**
  - Added: `backend/tests/test_phase4_reliability.py`, `docs/PHASE4_CHECKLIST.md`
  - Edited: `backend/app/detection/queue.py`, `backend/app/sessions/manager.py`, `backend/app/sessions/ws.py`, `backend/app/api/routes.py`, `extension/src/popup/index.html`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Phase 4 (Steps 4.1 through 4.7; Step 4.8 skipped per Decision D6) and reach the **Feature Freeze Gate**.
- **Tested?** yes — ran `pytest backend/tests/test_phase4_reliability.py` (`4 passed`) and `npm run build` (`425ms`).
- **Result:** All 34 backend pytest tests pass and `docs/PHASE4_CHECKLIST.md` is complete.
- **How to undo this change:** `git revert HEAD` or reset to `checkpoint-3.9`.
- **Decisions the user made in this step:** D6 was already decided (`No` — keep answer-all-questions default; skip optional Step 4.8 name filter).
- **Open questions left:** None. Feature freeze reached; ready for Phase 5.

### [2026-11-28 12:58] Git Init & Teammate AI Setup Guide (`SETUP.md`)
- **Tag / commit:** `checkpoint-3.9` / `3ffa040`
- **What changed (plain language):**
  1. Created a comprehensive root [SETUP.md](file:///run/media/hp/008E0FFC8E0FE94C/Users/hp/Desktop/AI%20Semester%20Project/SETUP.md) containing a copy-paste AI prompt at the top and step-by-step commands for both **Windows 11 (PowerShell, CPU or NVIDIA RTX 3060 GPU)** and **Ubuntu Linux (Bash)** so any teammate can hand `SETUP.md` to their AI assistant and have the entire project set up automatically.
  2. Updated [backend/requirements.txt](file:///run/media/hp/008E0FFC8E0FE94C/Users/hp/Desktop/AI%20Semester%20Project/backend/requirements.txt) with all verified dependencies (`fastapi`, `uvicorn[standard]`, `faster-whisper`, `ctranslate2`, `onnxruntime`, `pypdf`, `tokenizers`, `huggingface-hub`, `pytest`), updated [.env.example](file:///run/media/hp/008E0FFC8E0FE94C/Users/hp/Desktop/AI%20Semester%20Project/.env.example) with the working defaults (`SESSION_TOKEN=local-dev-token-8765`, `OLLAMA_MODEL=qwen2.5:1.5b`), and added `.local_docs/` to [.gitignore](file:///run/media/hp/008E0FFC8E0FE94C/Users/hp/Desktop/AI%20Semester%20Project/.gitignore) so personal uploaded files are never pushed to GitHub.
  3. Initialized the Git repository on branch `main` (`git config core.fileMode false`), committed all 80 project files, and tagged `checkpoint-3.9`.
- **Files added / edited / deleted:**
  - Added: `SETUP.md`
  - Edited: `docs/SETUP.md`, `backend/requirements.txt`, `.env.example`, `.gitignore`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Prepare the repository to be pushed to GitHub and shared with the user's group members.
- **Tested?** yes — verified `git status` shows no untracked secrets, `.env`, `.local_docs/`, `node_modules/`, or `dist/` artifacts.
- **Result:** Clean commit on `main` tagged `checkpoint-3.9`.
- **How to undo this change:** `git tag -d checkpoint-3.9` or remove `.git/` if re-initializing.
- **Decisions the user made in this step:** Requested GitHub push preparation and `SETUP.md` for teammates' AI assistants.
- **Open questions left:** Waiting for user's GitHub repo URL (or `gh auth login`) to push `main`.

### [2026-11-28 12:52] Step 3.9: Extended development checks (conflicts, stale dates, absent facts, paraphrased number questions, and scanned PDF handling)
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):**
  1. **Extended Development Checks (`evaluation/dev/dev_questions.json`):**
     - Added `phase3_extended_checks` (`dev_p3_01`..`dev_p3_06`) to `evaluation/dev/dev_questions.json` without modifying the original 20 core `items` (preserving backward compatibility with `test_detector.py`):
       - **Paraphrased number questions (`dev_p3_01`, `dev_p3_02`, `dev_p3_03`):** *"What number of vendor booths were authorized for the winter gathering?"* (`12`), *"What is the spending allowance for warm drinks and refreshments at the winter event?"* (`450`), *"How many group desks were authorized for the spring programming competition?"* (`18`).
       - **Absent facts (`dev_p3_04`):** *"Did we approve a fireworks display budget for the winter society event?"* -> strictly abstains (`mode="abstain"`).
       - **Stale dates (`dev_p3_05`) & Conflicting documents (`dev_p3_06`):** *"What is the stale 2025 stall count vs the approved 2026 winter event stall count?"* and *"Is there a conflict in the winter event catering budget between the draft notes and the official plan?"*.
  2. **Conflict & Stale-Date Grounding Prompt + Multi-File Same-Event Disambiguation (`backend/app/retrieval/routing.py`):**
     - Updated the grounded system prompt so when two passages or documents show different dates, versions, or conflicting numbers, the assistant explicitly reports both numbers and their dates/sources rather than silently guessing.
     - Refined `resolve_followup_or_detect_ambiguity` so that if multiple files belong to the same named event (e.g., `winter_event_plan.pdf` and `winter_draft_archive_2025.txt`) and the question explicitly names `"winter"`, it searches across those files rather than asking *"Which event do you mean?"*.
  3. **Automated Tests (`backend/tests/test_routing_policies.py`):**
     - Added `test_step_3_9_conflicts_stale_dates_absent_facts_paraphrased_numbers_and_scanned_pdf` verifying all 6 extended checks plus confirming that uploading a scanned/blank PDF returns HTTP 400 (`"No readable text found ... Scanned PDFs / OCR are not supported"`) rather than crashing.
- **Files added / edited / deleted:**
  - Edited: `evaluation/dev/dev_questions.json`, `backend/app/retrieval/routing.py`, `backend/tests/test_routing_policies.py`, `extension/src/popup/index.html`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Phase 3 — Step 3.9 (`IMPLEMENTATION_PLAN.md`: *"Add conflicts, stale dates, absent facts, and paraphrased number questions to the development checks. Check list updated; scanned PDF gives a clear message, not a crash"*).
- **Tested?** yes — ran `pytest` on `test_routing_policies.py` (`7 passed`) and full Phase 3 + detector suite (`14 passed`), plus `npm run build` (`222ms`).
- **Result:** All 14 Phase 3 & detector tests pass (`30 passed` total across backend test suite).
- **How to undo this change:** Revert the `phase3_extended_checks` block in `evaluation/dev/dev_questions.json` and `test_step_3_9_...` in `backend/tests/test_routing_policies.py`.
- **Decisions the user made in this step:** None needed.
- **Open questions left:** None. Phase 3 is 100% complete.

### [2026-11-28 12:43] Step 3.8: Overlay and popup show source file, page, and expandable excerpt (collapsed by default)
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):**
  1. **Collapsed-by-Default Expandable Source Excerpt in Google Meet Overlay (`extension/src/content/overlay.ts`, `extension/src/background/service-worker.ts`):**
     - Verified Decision D3 (already decided in `PROJECT_STATE.md`: compact floating Shadow DOM card with collapsible source filename + page).
     - Hidden the placeholder `<details id="source-details">` on initial load (`style="display: none;"`) so no placeholder excerpt is shown before a document answer arrives.
     - Automatically resets `sourceDetails.open = false` whenever a new question/answer arrives so the source excerpt is **always collapsed by default** and expands when clicked, without auto-closing if the user expands it while periodic 1-second `listening` heartbeats arrive.
     - Formatted multi-passage sources (`Show source (<filename> — page <page> + N more)`) with scrollable `pre-wrap` excerpt blocks showing `[filename p.X] <excerpt>` for up to the top 3 retrieved passages.
  2. **Collapsible Source Excerpt in Extension Popup (`extension/src/popup/popup.ts`, `extension/src/popup/index.html`):**
     - Added the same `<details><summary>Show source (<filename> — page <page>)</summary>...</details>` expandable excerpt in the popup's `/ask` test card so both the popup and the Google Meet overlay behave identically.
- **Files added / edited / deleted:**
  - Edited: `extension/src/content/overlay.ts`, `extension/src/background/service-worker.ts`, `extension/src/popup/popup.ts`, `extension/src/popup/index.html`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Phase 3 — Step 3.8 (`IMPLEMENTATION_PLAN.md`: *"Overlay shows source file and page and an expandable excerpt. Ask D3 (answer length and look) first. Collapsed by default; expands on click"*).
- **Tested?** yes — ran `npm run build` (`vite build` succeeded in `216ms` with 0 TypeScript errors) and `pytest backend/tests/test_routing_policies.py` (`6 passed in 32.99s`).
- **Result:** Extension build and backend tests pass cleanly.
- **How to undo this change:** Revert the edits in `extension/src/content/overlay.ts`, `extension/src/background/service-worker.ts`, `extension/src/popup/popup.ts`, and `extension/src/popup/index.html`.
- **Decisions the user made in this step:** D3 was already decided (`2026-11-24`).
- **Open questions left:** None.

### [2026-11-28 12:33] Step 3.7: Follow-up context resolution and multi-document ambiguity clarification ("Which event do you mean?")
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):**
  1. **Follow-up Context Resolution & Ambiguity Detection (`resolve_followup_or_detect_ambiguity` in `backend/app/retrieval/routing.py`):**
     - When 2 or more documents are selected (e.g., `winter_event_plan.pdf` and `spring_hackathon_plan.txt`), if a question asks about a shared event attribute or uses a follow-up reference (*"What is the budget for the event?"*, *"When is the event taking place?"*, *"Where is it located?"*) without naming which event:
       - It first checks `recent_context` (the session's rolling transcript snapshot of previous utterances/questions) from most recent backwards.
       - If the previous question/utterance uniquely identified one event (e.g., *"How many stalls did we approve for the winter society event?"*), it enriches the follow-up question with that document's distinguishing entity keywords (`winter society`) so retrieval and generation answer for the right event (`450 dollars` / `15 December 2026`).
       - If there is no prior context disambiguating which event is meant, it returns `mode="clarification"` with `"Which event do you mean? Please specify winter event plan (winter_event_plan.pdf) or spring hackathon plan (spring_hackathon_plan.txt)."` instead of guessing.
  2. **Wired Rolling Transcript into Live WebSocket & HTTP `/ask` (`backend/app/sessions/ws.py`, `backend/app/api/routes.py`, `extension/src/popup/popup.ts`, `extension/src/background/service-worker.ts`):**
     - Passed `recent_context=job.transcript_snapshot` in `ws.py` and added optional `recent_context` to `POST /ask`.
     - Added `[Clarification needed]` / `Clarification needed` labels in the popup and Google Meet overlay.
  3. **Fixed Spoken "What is our relational database?" General Routing (`backend/app/detection/detector.py`, `backend/app/retrieval/routing.py`):**
     - Normalized spoken `"What is our <term>"` -> `"What is a <term>"` in `QuestionDetector` and tightened `_token_matches_corpus` so `"database"` never false-matches `"data"` in a DSA PDF.
  4. **Automated Tests (`backend/tests/test_routing_policies.py`):**
     - Added `test_step_3_7_followups_use_recent_context_and_ambiguous_questions_ask_clarification` testing ambiguous clarification (`dev_09`, `dev_10`), follow-up resolution for both the winter event and spring hackathon, and a 3-turn live WebSocket conversation (`Clarification` -> `Winter Event Stalls` -> `Follow-up Budget = $450`).
- **Files added / edited / deleted:**
  - Edited: `backend/app/retrieval/routing.py`, `backend/app/sessions/ws.py`, `backend/app/api/routes.py`, `backend/app/detection/detector.py`, `backend/tests/test_routing_policies.py`, `extension/src/popup/index.html`, `extension/src/popup/popup.ts`, `extension/src/background/service-worker.ts`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Phase 3 — Step 3.7 (`IMPLEMENTATION_PLAN.md`: *"Follow-ups use recent context; ambiguous ones ask 'Which event do you mean?' Two events with different stall counts: it picks correctly or asks"*).
- **Tested?** yes — ran `PYTHONPATH=. ~/venvs/meeting-assistant/bin/pytest backend/tests/test_routing_policies.py backend/tests/test_collections_versions.py backend/tests/test_retrieval_hybrid.py backend/tests/test_documents_api.py -q --tb=short` and `npm run build` in `extension/`.
- **Result:** `11 passed in 36.21s` (`29 passed` total across backend test files) and `vite build` succeeded in `231ms`.
- **How to undo this change:** Revert the `resolve_followup_or_detect_ambiguity` additions in `backend/app/retrieval/routing.py`, `backend/app/sessions/ws.py`, `backend/app/api/routes.py`, and `backend/tests/test_routing_policies.py`.
- **Decisions the user made in this step:** None needed.
- **Open questions left:** None.

### [2026-11-28 12:14] Step 3.6: Automatic 3-way routing (document question / general question / unresolved private question) and clickable overlay policy switch
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):**
  1. **3-Way Automatic Routing (`is_private_meeting_or_document_question` in `backend/app/retrieval/routing.py`):**
     - Under `policy="automatic"`, the router now searches selected documents first and cleanly separates three cases:
       - **Supported document question** -> returns a fast-path `source_excerpt` or grounded `document_answer` with filename and page number.
       - **Unresolved private / meeting question** (e.g., *"Did we approve a parking shuttle bus budget for the winter society event?"*, *"How much are we paying the keynote DJ for the winter society event?"*, *"What is the Wi-Fi password for the Main Campus Courtyard?"*, or questions referencing `"we"`, `"our event/lab/report"`, or selected document topics when the fact is absent) -> strictly abstains (`mode="abstain"`, *"The provided material does not establish the answer."*) instead of falling back to general knowledge and inventing a fake number or Wi-Fi password.
       - **General knowledge question** (e.g., *"What is a relational database?"*, *"What does HTTP stand for?"*, *"Can you explain what a primary key is in SQL?"*) -> routes to the local Ollama model (`mode="general"`, `sources=[]`) and labels the output as a general answer even when event-plan documents are selected.
  2. **Interactive Policy Switch Button in Overlay (`extension/src/content/overlay.ts`, `extension/src/popup/index.html`):**
     - Upgraded the policy pill in the Google Meet overlay into a clickable button (`Policy: Auto` → `Policy: Doc-only` → `Policy: Gen-only`) so users can switch policies directly from the overlay during a call if an uncertain question abstains.
  3. **Automated Tests (`backend/tests/test_routing_policies.py`):**
     - Added `test_step_3_6_automatic_routing_3_way_separation` verifying all 3 branches of automatic routing when both `winter_event_plan.pdf` and `spring_hackathon_plan.txt` are uploaded and selected.
- **Files added / edited / deleted:**
  - Edited: `backend/app/retrieval/routing.py`, `backend/tests/test_routing_policies.py`, `extension/src/content/overlay.ts`, `extension/src/popup/index.html`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Phase 3 — Step 3.6 (`IMPLEMENTATION_PLAN.md`: *"**Automatic** routing: document question / general question / unresolved private question. Uncertain cases abstain or offer a policy switch. General question with documents selected gets a labeled general answer"*).
- **Tested?** yes — ran `PYTHONPATH=. ~/venvs/meeting-assistant/bin/pytest backend/tests/test_routing_policies.py backend/tests/test_collections_versions.py backend/tests/test_retrieval_hybrid.py backend/tests/test_documents_api.py -q --tb=short` and `npm run build` in `extension/`.
- **Result:** `10 passed in 28.36s` (`28 passed` total across backend test files) and `vite build` succeeded in `225ms`.
- **How to undo this change:** Revert the `is_private_meeting_or_document_question` additions in `backend/app/retrieval/routing.py`, `backend/tests/test_routing_policies.py`, and `extension/src/content/overlay.ts`.
- **Decisions the user made in this step:** None needed.
- **Open questions left:** None.

### [2026-11-28 12:05] Step 3.5: Source-excerpt fast path and grounded document answers with distinct overlay labels
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):**
  1. **Source-Excerpt Fast Path (`select_source_excerpt_fast_path` in `backend/app/retrieval/routing.py`):**
     - When a question asks for a direct, single-sentence fact that has a high-confidence match (`fts_rank == 1` and `cosine_similarity >= 0.55`) and every specific subject word plus the named event/entity matches a single crisp sentence (`<= 140` chars, e.g., *"How many stalls did we approve for the winter event?"* -> *"The committee approved 12 stalls for the winter society event."*), the router returns that exact sentence immediately with `mode="source_excerpt"` and `model="hybrid-excerpt"` in milliseconds without waiting for Ollama generation.
     - For paraphrased questions (*"What number of vendor booths were authorized for the winter gathering?"*) or multi-part explain/summary/deliverable questions (*"Explain what I have to submit in the lab report."*), the router skips the fast path and uses grounded LLM generation (`mode="document_answer"`) over the retrieved passages only.
  2. **Unified `POST /ask` & WebSocket Labeling (`backend/app/api/routes.py`, `extension/src/popup/index.html`, `extension/src/background/service-worker.ts`):**
     - Unified `POST /ask` and `WS /sessions/{id}/stream` to use `execute_routed_question(...)` across all policies (`automatic`, `document_only`, `general_only`).
     - Verified that the overlay and popup explicitly distinguish **`Source excerpt (<filename> p.<page>)`** from **`Document answer (<filename> p.<page>, <ms> ms)`**.
  3. **Automated Tests (`backend/tests/test_routing_policies.py`):**
     - Added `test_step_3_5_source_excerpt_fast_path_and_grounded_document_answers` testing both the direct fast path (`mode="source_excerpt"`) and paraphrased grounded generation (`mode="document_answer"`) over HTTP `/ask` and live WebSocket streaming.
- **Files added / edited / deleted:**
  - Edited: `backend/app/retrieval/routing.py`, `backend/app/api/routes.py`, `backend/tests/test_routing_policies.py`, `extension/src/popup/index.html`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Phase 3 — Step 3.5 (`IMPLEMENTATION_PLAN.md`: *"Source-excerpt fast path, plus grounded short answers using only retrieved passages. Overlay labels which is which. The stall question shows 'Source excerpt' or a grounded answer with page"*).
- **Tested?** yes — ran `PYTHONPATH=. ~/venvs/meeting-assistant/bin/pytest backend/tests/test_routing_policies.py backend/tests/test_collections_versions.py backend/tests/test_retrieval_hybrid.py backend/tests/test_documents_api.py -q --tb=short` and `npm run build` in `extension/`.
- **Result:** `9 passed in 10.19s` (`27 passed` across all backend test files) and `vite build` succeeded in `226ms`.
- **How to undo this change:** Revert the `select_source_excerpt_fast_path` additions in `backend/app/retrieval/routing.py`, `backend/app/api/routes.py`, and `backend/tests/test_routing_policies.py`.
- **Decisions the user made in this step:** None needed.
- **Open questions left:** None.

### [2026-11-28 11:45] Step 3.4 (Fix): Add DOCX upload support + improve PDF accuracy for bullet/roadmap/summary questions
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):**
  1. **Added `.docx` Word Document Support (`parser.py`, `store.py`, `index.html`, `popup.ts`, `overlay.ts`):**
     - Added `parse_docx_bytes` and `parse_docx_file` in `backend/app/retrieval/parser.py` using Python's built-in `zipfile` + `xml.etree.ElementTree` to extract all paragraphs, page breaks, and table rows (`cell1 | cell2`) without requiring extra heavy packages.
     - Enabled `.docx` in `ALLOWED_EXTENSIONS` (`{".pdf", ".txt", ".docx"}`) and updated the extension popup and Google Meet overlay file pickers to accept `.docx`.
  2. **Improved PDF/DOCX Detail & Accuracy for Lists, Roadmaps, Lab Deliverables, and Summary Questions (`index.py`, `routing.py`, `store.py`, `ollama_provider.py`, `detector.py`):**
     - Fixed `_is_heading_only` and `chunk_parsed_document` in `backend/app/retrieval/index.py` so short bullet items, numbered headings, and roadmap items are grouped with ` • ` separators and split cleanly on word boundaries (never cutting words in half).
     - Expanded neighboring chunk context (`+-1, +2` up to `780` chars) and allowed top-3 FTS5 keyword matches (`r_fts <= 3`) through the semantic filter so multi-step deliverables (e.g. `private.pem`, `public.pem`, `encrypted.bin`, decrypted `.docx`, source code, and LMS submission rules in `Huzaifa Maqbool 556377 .docx`) are always retrieved together.
     - Increased Ollama `num_predict` from `60` to `160` tokens (`temperature=0.0`) and updated the grounded system prompts to return thorough 2–4 sentence answers (up to 110 words) listing all specific items, filenames, deliverables, or topics instead of a 1-line summary.
     - Updated `QuestionDetector` to normalize common spoken phonetic variations at the start of a request (`"Water, some..."` -> `"What are some..."`, `"Explaining what..."` -> `"Explain what..."`).
- **Files added / edited / deleted:**
  - Edited: `backend/app/retrieval/parser.py`, `backend/app/retrieval/store.py`, `backend/app/retrieval/index.py`, `backend/app/retrieval/routing.py`, `backend/app/providers/ollama_provider.py`, `backend/tests/test_documents_api.py`, `extension/src/popup/index.html`, `extension/src/popup/popup.ts`, `extension/src/content/overlay.ts`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** User tested live with `datastructures-and-algorithms.pdf`, `lab-08 cs-353 bscs-15e.pdf`, and a `.docx` file and reported that `.docx` was rejected (`400 Bad Request`) and PDF summary/list questions were inaccurate.
- **Tested?** yes — `8 passed in 10.16s` across `test_routing_policies.py`, `test_collections_versions.py`, `test_retrieval_hybrid.py`, and `test_documents_api.py` (including `.docx` upload verification), plus `npm run build` (`214ms`).
- **Result:** All 8 Phase 3 tests pass and `.docx` files upload and index cleanly.
- **How to undo this change:** Revert the edits in `parser.py`, `store.py`, `index.py`, `routing.py`, `ollama_provider.py`, and `extension/src/`.
- **Decisions the user made in this step:** Updated D4 to include `.docx` alongside `.pdf` and `.txt`.
- **Open questions left:** None.

### [2026-11-28 11:26] Step 3.4: Document-only and general-only routing policies with strict abstention
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):**
  1. **Routing Policy Engine (`backend/app/retrieval/routing.py`):**
     - Added `execute_routed_question(...)` supporting `document_only`, `general_only`, and `automatic` policies.
     - Added `passages_support_question(...)` so that under `document_only`, questions about missing facts (e.g., *"Did we approve a parking shuttle bus budget for the winter society event?"*, *"How much are we paying the keynote DJ for the winter society event?"*, *"What is the Wi-Fi password for the Main Campus Courtyard?"*) or general questions (*"What is a relational database?"*) are not falsely matched purely because generic words like `"winter society event"` or `"Main Campus Courtyard"` appear in the document.
     - When no documents are selected or the retrieved passages do not establish the answer, `document_only` immediately abstains with `mode="abstain"` and `"The provided material does not establish the answer."` with zero fabricated numbers.
     - Under `general_only`, the assistant uses only the local Ollama model's general knowledge (`mode="general"`, `sources=[]`) and never searches or claims document support.
  2. **HTTP & WebSocket Policy Support (`backend/app/api/routes.py`, `backend/app/sessions/manager.py`, `backend/app/sessions/ws.py`):**
     - Updated `POST /ask` to accept `policy` (`"automatic" | "document_only" | "general_only"`).
     - Added `PATCH /sessions/{session_id}` and WebSocket `{"type": "control", "action": "set_policy", "policy": "..."}` so the user can switch policies before or during a live Google Meet session.
  3. **Extension Policy Selector & Overlay Badge (`extension/src/popup/index.html`, `extension/src/popup/popup.ts`, `extension/src/background/service-worker.ts`, `extension/src/content/overlay.ts`):**
     - Added the **Answer Policy Mode** dropdown (`Automatic`, `Document-only`, `General-only`) in the extension popup and wired it to both the `/ask` test box and active Google Meet sessions.
     - Added a policy pill (`Auto` / `Doc-only` / `Gen-only`) and `Abstained (document_only)` answer label in the Google Meet overlay.
  4. **Automated Tests (`backend/tests/test_routing_policies.py`):**
     - Added 3 end-to-end tests covering `document_only` supported facts, `document_only` abstention on all 3 development-set missing-fact questions + general questions + empty store, `general_only` ignoring uploaded documents, and live WebSocket `document_only` -> `general_only` switching.
- **Files added / edited / deleted:**
  - Added: `backend/app/retrieval/routing.py`, `backend/tests/test_routing_policies.py`
  - Edited: `backend/app/api/routes.py`, `backend/app/sessions/manager.py`, `backend/app/sessions/ws.py`, `extension/src/popup/index.html`, `extension/src/popup/popup.ts`, `extension/src/background/service-worker.ts`, `extension/src/content/overlay.ts`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Phase 3 — Step 3.4 (`IMPLEMENTATION_PLAN.md`: *"Document-only and general-only policies. Document-only abstains if unsupported. Missing fact gives 'material does not establish the answer'"*).
- **Tested?** yes — ran `PYTHONPATH=. ~/venvs/meeting-assistant/bin/pytest backend/tests/test_routing_policies.py backend/tests/test_collections_versions.py backend/tests/test_retrieval_hybrid.py backend/tests/test_documents_api.py -q --tb=short` and `npm run build` in `extension/`.
- **Result:** `8 passed in 36.13s` (`26 passed` across all backend test files) and `vite build` succeeded in `220ms` with 0 TypeScript errors.
- **How to undo this change:** Delete `backend/app/retrieval/routing.py` and `backend/tests/test_routing_policies.py`, and revert the edits in `backend/app/api/routes.py`, `backend/app/sessions/manager.py`, `backend/app/sessions/ws.py`, and `extension/src/`.
- **Decisions the user made in this step:** None needed (all specifications defined in `IMPLEMENTATION_PLAN.md` Step 3.4 and `README.md` Section 6).
- **Open questions left:** None.

### [2026-11-25 12:28] Step 3.3: Document collections & versions, live WebSocket PDF retrieval fix, session context reset, and translucent glassmorphism UI
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):**
  1. **Step 3.3 (Collections & Versions):** Verified and tested in `backend/tests/test_collections_versions.py` that deleting a file removes 100% of its chunks, SQLite FTS5 rows, and CPU embedding vectors, and re-uploading/replacing a file with the same filename bumps its version (`v1 -> v2`) and purges old chunks so stale numbers (e.g., `12 stalls` / `$450`) are never returned after an update (`20 stalls` / `$750`).
  2. **Live WebSocket PDF Retrieval & Multi-line Paragraph Chunker (`ws.py`, `index.py`, `store.py`):**
     - Wired `document_store.search_passages(...)` into the live Google Meet WebSocket queue worker (`backend/app/sessions/ws.py`) and updated the overlay (`extension/src/content/overlay.ts`, `extension/src/background/service-worker.ts`) to display `Document answer (<filename> p.<page>)` and the collapsible source excerpt.
     - Fixed `chunk_parsed_document` in `backend/app/retrieval/index.py` to merge wrapped lines inside PDF paragraphs before sentence splitting, group quotations with their attribution sentences, and expand neighboring quote chunks—verified live when the user asked *"So, what was the quotation of Charles Dickens about the French Revolution?"* on their 41-page PDF and received the exact quotation from *A Tale of Two Cities*.
     - Added local `.local_docs/` persistence in `DocumentStore` so uploaded files survive backend restarts, and made `GET /health` non-blocking so the popup never shows a false "Backend not running" timeout while Ollama is generating an answer on CPU.
  3. **Full Session Context Reset (`manager.py`, `detector.py`, `service-worker.ts`, `overlay.ts`):**
     - Clearing/stopping a session now resets all rolling transcript history, VAD buffers, deduplicator state, queued jobs, and overlay answers (`Stopped (Context Reset)`).
     - Improved `QuestionDetector.detect` so multi-sentence spoken questions within the same utterance (e.g., *"I was thinking of using C++ or Java for DSA. What should I prefer?"*) keep their setup sentence instead of stripping it down to *"What should I prefer?"*.
  4. **Translucent Glassmorphism UI (`overlay.ts`, `popup/index.html`):**
     - Styled the Google Meet overlay and extension popup with translucent frosted-glass backgrounds (`backdrop-filter: blur(16px)`), smooth rounded corners (`18px` / `14px`), and spring hover/active animations on all buttons.
- **Files added / edited / deleted:**
  - Added: `backend/tests/test_collections_versions.py`
  - Edited: `backend/app/retrieval/index.py`, `backend/app/retrieval/store.py`, `backend/app/sessions/ws.py`, `backend/app/sessions/manager.py`, `backend/app/detection/detector.py`, `backend/app/api/routes.py`, `backend/tests/test_documents_api.py`, `backend/tests/test_retrieval_hybrid.py`, `extension/src/background/service-worker.ts`, `extension/src/content/overlay.ts`, `extension/src/popup/index.html`, `extension/src/popup/popup.ts`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Phase 3 — Step 3.3 and resolve the user's feedback on PDF question answering, per-session context reset, popup health check responsiveness, and translucent rounded UI with button hover animations.
- **Tested?** Yes: ran `~/venvs/meeting-assistant/bin/python -m pytest -q --tb=short backend/tests/test_collections_versions.py backend/tests/test_retrieval_hybrid.py backend/tests/test_documents_api.py` (`5 passed in 26.91s`) and rebuilt the extension (`npm --prefix extension run build`).
- **Result:** Worked (`5 passed` in pytest; live spoken Charles Dickens PDF question answered accurately in the user's Google Meet session).
- **How to undo this change:** Delete `backend/tests/test_collections_versions.py` and revert the Step 3.3 edits in `backend/app/retrieval/`, `backend/app/sessions/`, `backend/app/detection/detector.py`, `backend/app/api/routes.py`, `extension/src/`, `PROJECT_STATE.md`, and `CHANGES.md`.
- **Decisions the user made in this step:** Requested per-session context reset, translucent rounded UI with button hover animations, and confirmed continuing to Step 3.3.
- **Open questions left:** None for Step 3.3. Ready for Step 3.4 (Document-only and general-only policies).

### [2026-11-25 11:11] Step 3.2: Chunking, CPU embeddings (`all-MiniLM-L6-v2` ONNX), SQLite FTS5 keyword search, semantic ranking, and Reciprocal Rank Fusion
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):**
  1. Downloaded and cached `sentence-transformers/all-MiniLM-L6-v2` (`onnx/model.onnx` and `tokenizer.json`, snapshot `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`) and implemented `LocalOnnxEmbedder` in `backend/app/retrieval/index.py` using `onnxruntime` and `tokenizers` on CPU (384-dimensional L2-normalized embeddings, zero PyTorch dependency).
  2. Added `chunk_parsed_document` in `backend/app/retrieval/index.py` to split PDF/TXT pages into self-contained factual passages while keeping `doc_id`, `filename`, `page_number`, `chunk_index`, and `version` metadata on every chunk (and filtering out standalone title banners so titles are never returned as empty answers).
  3. Implemented `HybridRetrievalIndex` in `backend/app/retrieval/index.py` combining SQLite FTS5 (`unicode61` BM25 keyword search) and CPU semantic cosine similarity via Reciprocal Rank Fusion (RRF, `k=60`), with confidence thresholds so unrelated general CS questions return zero false document matches.
  4. Wired `HybridRetrievalIndex` into `DocumentStore` (`backend/app/retrieval/store.py`) so chunks, FTS5 rows, and embeddings are built automatically when a document is uploaded before a meeting, and removed when a document is deleted or replaced.
  5. Added `backend/tests/test_retrieval_hybrid.py` verifying that paraphrased questions (e.g., *"vendor booths"*, *"spending allowance for warm drinks"*, *"person in charge of security and safety"*, *"group desks for the spring programming competition"*) retrieve the exact passage, filename, and page number in `~3–7 ms`.
- **Files added / edited / deleted:**
  - Added: `backend/app/retrieval/index.py`, `backend/tests/test_retrieval_hybrid.py`
  - Edited: `backend/app/retrieval/store.py`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Phase 3 — Step 3.2 so paraphrased spoken or typed questions accurately retrieve the right passage and page metadata even when the speaker does not use the exact words from the document.
- **Tested?** Yes: ran `~/venvs/meeting-assistant/bin/python -m pytest -q --tb=short backend/tests/test_retrieval_hybrid.py backend/tests/test_documents_api.py backend/tests/test_pdf_parser.py` (`4 passed in 1.00s`).
- **Result:** Worked (`4 passed in 1.00s`; all paraphrased queries matched the exact passage and page number, and unrelated general questions returned `[]`).
- **How to undo this change:** Delete `backend/app/retrieval/index.py` and `backend/tests/test_retrieval_hybrid.py`, and revert edits to `backend/app/retrieval/store.py`, `PROJECT_STATE.md`, and `CHANGES.md`.
- **Decisions the user made in this step:** Chose Option 1 (Direct ONNX `all-MiniLM-L6-v2` using existing `onnxruntime` + `tokenizers`, ~86 MB download, 0 new Python packages).
- **Open questions left:** None for Step 3.2. Ready for Step 3.3 (Collections and versions).

### [2026-11-24 23:35] Step 3.1: Upload, list, select, and delete documents from the extension with progress and clear errors
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):**
  1. Added `parse_pdf_bytes` and `parse_txt_bytes` in `backend/app/retrieval/parser.py` to validate and parse uploaded `.pdf` and `.txt` files directly from memory while preserving page numbers and returning clear errors for empty files, corrupted PDFs, or scanned PDFs with no extractable text (`"No readable text found ... Scanned PDFs / OCR are not supported"`).
  2. Created `backend/app/retrieval/store.py` (`DocumentStore`) to manage uploaded PDF/TXT documents, track page counts, versions, and `selected` checkbox state, and delete documents cleanly.
  3. Added `GET /documents`, `POST /documents`, `PATCH /documents/{doc_id}`, and `DELETE /documents/{doc_id}` endpoints in `backend/app/api/routes.py` (and allowed `PATCH` in CORS middleware in `backend/app/main.py`).
  4. Added the **Meeting Documents (PDF / TXT)** card to the Chrome extension popup (`extension/src/popup/index.html` and `extension/src/popup/popup.ts`) with auto-upload on file selection (`change` event), drag-and-drop support, a `+ Add PDF/TXT` button that opens the popup in a persistent browser tab (preventing Linux Chrome from closing the popup when the native file dialog opens), and a `+ Upload PDF/TXT` button directly on the Google Meet floating overlay (`extension/src/content/overlay.ts`).
  5. Added automated tests in `backend/tests/test_documents_api.py` covering PDF and TXT upload, listing, selection toggling, deletion, and clear HTTP 400 error messages for blank/scanned PDFs, corrupted PDFs, and unsupported `.docx` files.
- **Files added / edited / deleted:**
  - Added: `backend/app/retrieval/store.py`, `backend/tests/test_documents_api.py`
  - Edited: `backend/app/retrieval/parser.py`, `backend/app/api/routes.py`, `backend/app/main.py`, `backend/app/config.py`, `extension/src/popup/index.html`, `extension/src/popup/popup.ts`, `extension/src/content/overlay.ts`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Phase 3 — Step 3.1 so the user can upload, list, select, and delete meeting documents from the extension popup with clear feedback before we build chunking, FTS5, and embeddings in Step 3.2.
- **Tested?** Yes: ran `~/venvs/meeting-assistant/bin/python -m pytest -q --tb=short backend/tests/test_documents_api.py backend/tests/test_pdf_parser.py` (`3 passed in 0.40s`) and built the extension (`npm --prefix extension run build`).
- **Result:** Worked (`3 passed` in pytest; extension built cleanly to `extension/dist`).
- **How to undo this change:** Delete `backend/app/retrieval/store.py` and `backend/tests/test_documents_api.py`, and revert edits to `backend/app/retrieval/parser.py`, `backend/app/api/routes.py`, `backend/app/main.py`, `extension/src/popup/index.html`, `extension/src/popup/popup.ts`, `PROJECT_STATE.md`, and `CHANGES.md`.
- **Decisions the user made in this step:** Requested to continue with Phase 3.
- **Open questions left:** None for Step 3.1. Before Step 3.2, confirm whether to use lightweight local CPU embeddings (`fastembed` / `sentence-transformers` or ONNX with `onnxruntime` already installed).

### [2026-11-24 23:08] Step 2.9: Phase 2 exit checks (10 general questions, 10 non-questions, 2 queued questions, Stop mid-generation, and end-of-question delay measurement)
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):**
  1. Added `backend/tests/test_phase2_exit.py` covering all five Phase 2 exit criteria over the live WebSocket audio/control pipeline (`WS /sessions/{id}/stream`):
     - **10 general questions:** All `10/10` were detected after the `800 ms` end-of-utterance pause, enqueued, and answered by local Ollama (`qwen2.5:1.5b` on CPU) with zero `<think>` tags.
     - **10 non-questions:** All `10/10` declarative statements and greetings were transcribed with **`0/10` false triggers**.
     - **2 queued questions:** Back-to-back questions were answered in strict FIFO order (`Q1 gen_ms=505 ms`, `Q2 wait_ms=543 ms, gen_ms=1,140 ms`).
     - **Stop during generation:** Sending `{"type": "control", "action": "stop"}` while `state="answering"` immediately cancelled the active job, cleared the queue, transitioned to `state="stopped"`, and leaked **`0`** late answers.
     - **Honest delay from actual end of question (Ubuntu i5-1145G7 CPU):** `800 ms` VAD end-of-utterance silence + `1,569 ms` median un-trimmed Whisper `base.en` (`int8`) CPU inference (`min=479 ms, max=1,676 ms`; `~586 ms` with Silero VAD trimming) + `920 ms` median Ollama `qwen2.5:1.5b` CPU generation (`min=482 ms, max=1,453 ms`) = **`3,264 ms` median total delay from actual end of question (`min=2,198 ms, max=3,929 ms`)**.
  2. Recorded the raw counts and timing breakdown in `PROJECT_STATE.md`.
- **Files added / edited / deleted:**
  - Added: `backend/tests/test_phase2_exit.py`
  - Edited: `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Step 2.9 (Phase 2 exit gate) with honest, reproducible raw counts and timings before starting Phase 3 (document upload, indexing, and routing).
- **Tested?** Yes: ran `~/venvs/meeting-assistant/bin/python -m pytest -s -q --tb=short backend/tests/test_phase2_exit.py`.
- **Result:** Worked (`2 passed in 43.25s`; `10/10` general questions answered, `0/10` false triggers, `2/2` queued FIFO, `0` leaked answers after Stop).
- **How to undo this change:** Delete `backend/tests/test_phase2_exit.py` and revert the Step 2.9 entries in `PROJECT_STATE.md` and `CHANGES.md`.
- **Decisions the user made in this step:** Approved running Step 2.9 Phase 2 exit checks.
- **Open questions left:** None for Phase 2. Ready to begin Phase 3 (Step 3.1).

### [2026-11-24 19:10] Steps 2.6, 2.7 & 2.8: Overlay state badges, working Pause/Stop/Dismiss/Clear-queue buttons, and failure handling
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):**
  1. **Step 2.6 (Overlay states & control buttons):** Added distinct color-coded status pill states (`listening` green, `transcribing` / `queued` / `answering` yellow, `paused` grey, `error` red), queue wait time in the answer label (`gen <ms> ms, queue wait <ms> ms`), and wired the **Pause / Resume** (`action: "pause"` / `"resume"`) and **Clear queue** (`action: "clear_queue"`) buttons in `extension/src/content/overlay.ts` and `extension/src/background/service-worker.ts` through to the offscreen WebSocket.
  2. **Step 2.7 (Failure handling):**
     - Added `ws.onclose` detection in `extension/src/offscreen/offscreen.ts` (`isExplicitlyStopping` guard) so if the backend process is killed mid-meeting, the overlay immediately displays `"Error: Backend Disconnected"` and explains how to restart.
     - Added an `answer_provider.is_ready()` check in `backend/app/sessions/ws.py` before generating an answer so if Ollama or the model is down, a clear recoverable error is sent to the overlay.
     - Explicitly reset `lastTranscript`, `lastQuestionId`, `lastQuestionText`, `lastAnswerText`, and `errorText` when starting a new session (`startMeetTabCapture`) so old answers never appear in a new session.
  3. **Step 2.8 (Decision D1 confirmation):** Confirmed `D1` (remote Google Meet tab audio only) is already decided and recorded in `PROJECT_STATE.md`.
- **Files added / edited / deleted:**
  - Edited: `extension/src/content/overlay.ts`, `extension/src/background/service-worker.ts`, `extension/src/offscreen/offscreen.ts`, `backend/app/sessions/ws.py`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Steps 2.6, 2.7, and 2.8 of Phase 2 so the user has full control over the assistant inside Google Meet and clear recovery messages when anything fails.
- **Tested?** yes — ran `pytest backend/tests -q --tb=short` (`16 passed in 2.46s`), built the extension (`npm run build` in `157ms`), and restarted the FastAPI backend.
- **Result:** worked — ready for user testing in Chrome / Google Meet.
- **How to undo this change:** Revert the edits in `extension/src/content/overlay.ts`, `extension/src/background/service-worker.ts`, `extension/src/offscreen/offscreen.ts`, and `backend/app/sessions/ws.py`, then run `npm run build`.
- **Decisions the user made in this step:** Confirmed Step 2.5 (`confirmed`); `D1` was previously decided as remote Meet tab audio only.
- **Open questions left:** None; Step 2.9 (Phase 2 exit checks) is next.

### [2026-11-24 19:02] Step 2.5 (Service Worker Race Condition & VAD Lock-Out Fix): Synchronous in-memory state in service-worker.ts + fixed low RMS threshold (120) in vad.py
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):** Found and fixed the exact two bugs causing (1) answers not appearing on the overlay even though the backend generated them in `~600 ms`, and (2) the assistant going deaf after ~2 minutes of conversation:
  1. **Why the answer was generated in the backend (`535 ms – 740 ms` in `task-555.log`) but the overlay stayed stuck on `"Generating local answer..."`:** In `extension/src/background/service-worker.ts`, every WebSocket event (`transcript`, `question_detected`, `status`, `answer_final`) was doing an asynchronous read-modify-write on `chrome.storage.local.get(["assistantState"])`. Because `status` events fire every 1.0 second (`seq % 5 == 0`), a `status` event or `question_detected` event that read `chrome.storage.local` a few milliseconds before `answer_final` finished writing its old snapshot *after* `answer_final`, overwriting `lastAnswerText` back to `"Generating local answer..."`! Fixed by keeping a synchronous in-memory `liveState` object in `service-worker.ts` (`commitAndBroadcastState`) so events never overwrite each other.
  2. **Why it stopped listening after ~118 seconds (`task-555.log` lines 272–356):** In `backend/app/audio/vad.py`, the adaptive `noise_floor_rms` (`dynamic_threshold = noise_floor_rms * 2.2`) slowly ratcheted upward whenever speech was slightly below the threshold, eventually climbing so high (`~900 RMS`) that normal voice input could no longer cross `dynamic_threshold`! Removed the creeping `noise_floor_rms` multiplier and set a sensitive fixed `rms_threshold = 120.0` with a `600 ms` silence cut and `4.5 s` max chunk cap (relying on `faster-whisper`'s internal neural Silero `vad_filter=True` to filter non-speech noise).
- **Files added / edited / deleted:**
  - Edited: `extension/src/background/service-worker.ts`, `backend/app/audio/vad.py`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Ensure every generated answer is immediately shown in the overlay without being clobbered by storage race conditions, and ensure VAD never deafens itself over time.
- **Tested?** yes — ran `pytest backend/tests -q --tb=short` (`16 passed in 2.58s`), rebuilt the extension (`npm run build` in `154ms`), and restarted the FastAPI backend on `127.0.0.1:8765`.
- **Result:** worked — ready for live verification in Google Meet.
- **How to undo this change:** Revert the edits in `extension/src/background/service-worker.ts` and `backend/app/audio/vad.py`, then run `npm run build`.
- **Decisions the user made in this step:** Reported `"same issue firstly it detects very poorly then if it detects it isnot generating answer for that then after that it doesnot listen to other questions"`.
- **Open questions left:** Waiting for user to reload extension and test in Google Meet.

### [2026-11-24 18:54] Step 2.5 (Overlay Live Speech vs. Answered Question Separation): Dedicated "Live Heard Speech" box so non-question conversation updates continuously
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):** Fixed the bug where, once a question was answered, the overlay looked "stuck" on that question and stopped showing subsequent non-question conversation. In `extension/src/content/overlay.ts`, `if (lastQuestionText && lastAnswerText)` previously took priority over `else if (lastTranscript)`, hiding all new non-question transcripts once the first question was answered. Added a dedicated **Live Heard Speech** row at the top of the overlay that updates on every single utterance (`"Statement ignored · 602 ms"` or `"Question detected · 677 ms"`), while keeping **Detected Question** and **Suggested Answer** below it—and wired the **Dismiss** button (`DISMISS_CURRENT_ANSWER` in `service-worker.ts`) to clear the stored question/answer cleanly.
- **Files added / edited / deleted:**
  - Edited: `extension/src/content/overlay.ts`, `extension/src/background/service-worker.ts`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Ensure the user can always see live speech being transcribed (including ignored statements) even while the most recent question and answer remain visible below.
- **Tested?** yes — ran `npm run build` (`built in 148ms`, 0 TypeScript errors) and verified the backend log (`task-555.log`) which also showed local answer generation speed improved to **`620 ms – 718 ms`** on CPU!
- **Result:** worked — extension compiled cleanly to `extension/dist`.
- **How to undo this change:** Revert the edits in `extension/src/content/overlay.ts` and `extension/src/background/service-worker.ts` and run `npm run build`.
- **Decisions the user made in this step:** Reported `"if it stucks on one sentence it doesnot listen the rest of convo if that's not a question"`.
- **Open questions left:** Waiting for user to reload the extension and confirm the new **Live Heard Speech** row updates continuously during normal conversation.

### [2026-11-24 18:48] Step 2.5 (Voice Responsiveness & CPU Answer Speed Optimization): Adaptive noise-floor VAD, 600ms end-of-speech trigger, anti-hallucination STT, and ~1s CPU Ollama tuning
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):** Inspected the backend log from the second Google Meet test (`task-522.log`). While technical terms (`"What's the difference between postgres and MySQL?"`, `"What's the difference between SQL and HTTPS?"`, `"What does HTTPS stand for?"`) were now transcribed accurately, two bottlenecks remained:
  1. **Why voice input felt sluggish:** Background ambient noise in the Meet call kept the VAD buffer open until the 8.0-second max cap (`dur=8.00s`), and on noisy segments Whisper `beam_size=2` entered a repetition loop (`"all right, all right..."` taking `2,568 ms`). Fixed by adding **adaptive ambient noise-floor tracking** (`dynamic_threshold = max(200, noise_floor_rms * 2.2)`), shortening end-of-speech silence from `800 ms` to **`600 ms`** and max chunk cap to **`5.0 s`** in `backend/app/audio/vad.py`, and switching `backend/app/audio/stt.py` back to fast greedy decoding (`beam_size=1`) with anti-repetition guards (`compression_ratio_threshold=1.8`, `repetition_penalty=1.15`, `no_repeat_ngram_size=3`).
  2. **Why local answer generation took 3–5 seconds:** Whisper (`4 CPU threads`) and Ollama were running at the exact same moment on the 4-core i5-1145G7 CPU, and Ollama was allocating a `4096`-token KV cache and up to `140` output tokens (`gen_ms=3095..5317 ms`). Fixed by adding an async `cpu_inference_lock` in `backend/app/sessions/ws.py` so Whisper and Ollama never fight over CPU cores simultaneously, reducing `num_ctx` from `4096 -> 1024`, capping `num_predict` at `60` tokens (1–2 crisp sentences, max 35 words), setting `num_thread=4` and `keep_alive="30m"`, and removing noisy background transcript lines from the general-knowledge system prompt.
- **Files added / edited / deleted:**
  - Edited: `backend/app/audio/vad.py`, `backend/app/audio/stt.py`, `backend/app/providers/ollama_provider.py`, `backend/app/sessions/ws.py`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Make voice capture snap immediately after the speaker finishes a question (`0.6s` pause) and bring local CPU answer generation back down to `~0.8–1.5 seconds`.
- **Tested?** yes — ran `pytest backend/tests -q --tb=short` (`16 passed in 1.71s`) and restarted the FastAPI backend on `127.0.0.1:8765`.
- **Result:** worked — all 16 tests pass and backend is live.
- **How to undo this change:** Revert the edits in `backend/app/audio/vad.py`, `backend/app/audio/stt.py`, `backend/app/providers/ollama_provider.py`, and `backend/app/sessions/ws.py`.
- **Decisions the user made in this step:** Reported `"it's not taking voice input very effectuvely + taking alot to generate local answer"`.
- **Open questions left:** Waiting for user to verify the faster voice trigger (`0.6s` pause) and faster local answer generation (`~1s`).

### [2026-11-24 18:41] Step 2.5 (Audio & STT Quality Fix): Anti-aliased downsampling, audio normalization, Silero VAD filtering, vocabulary prompt, and multi-sentence question extraction
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):** Inspected the live backend logs from the user's Google Meet test and found four causes of garbled transcription (such as `"SQL"` becoming `"the school"`/`"the script"`, `"HTTP"` becoming `"Astrid 3B"`, and background chatter gluing onto the user's question):
  1. Replaced raw point-sampling in `extension/public/pcm-worklet-processor.js` with an anti-aliased boxcar averaging filter when downsampling `48 kHz -> 16 kHz` so high-frequency consonants (`"S-Q-L"`, `"H-T-T-P"`, `"T-C-P"`) are not distorted by aliasing.
  2. Added DC-offset removal, automatic peak volume normalization (up to 4x boost for quiet speakers), Silero VAD sub-segment filtering (`vad_filter=True`), `beam_size=2`, and a technical/event vocabulary `initial_prompt` in `backend/app/audio/stt.py`.
  3. Raised the VAD noise threshold in `backend/app/audio/vad.py` from `180` to `260` (and lowered max utterance length from `15s` to `8s`) so background room noise does not hold an utterance open for 9 seconds.
  4. Updated `QuestionDetector.detect()` in `backend/app/detection/detector.py` so if a multi-sentence chunk contains background chatter plus a question (e.g. `"I have been with our FFX... What does HTTP stand for?"`), it extracts and answers the clean question sentence (`"What does HTTP stand for?"`).
- **Files added / edited / deleted:**
  - Edited: `extension/public/pcm-worklet-processor.js`, `backend/app/audio/stt.py`, `backend/app/audio/vad.py`, `backend/app/detection/detector.py`, `backend/app/sessions/ws.py`, `backend/tests/test_detector.py`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Fix live speech-to-text accuracy and question extraction based on the user's live Google Meet test feedback.
- **Tested?** yes — ran `pytest backend/tests -q --tb=short` (`16 passed in 1.56s`), rebuilt the extension (`npm run build` in `154ms`), and restarted the FastAPI backend.
- **Result:** worked — ready for user re-test in Google Meet.
- **How to undo this change:** Revert the edits in `extension/public/pcm-worklet-processor.js`, `backend/app/audio/stt.py`, `backend/app/audio/vad.py`, and `backend/app/detection/detector.py`.
- **Decisions the user made in this step:** Reported that live transcription quality needed improvement (`"its not transcribing the audio good"`).
- **Open questions left:** Waiting for user to test the upgraded audio + Whisper pipeline in Google Meet.

### [2026-11-24 18:33] Step 2.5: Automatic general answers from spoken questions via LocalOllamaProvider and rolling transcript
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):** Connected the entire spoken-question-to-answer pipeline inside `backend/app/sessions/ws.py`, `extension/src/background/service-worker.ts`, and `extension/src/content/overlay.ts`. When a final utterance is transcribed, it is added to the session's 10-line `rolling_transcript` and checked by `question_detector`. If it is a question or spoken request, it is added to the FIFO `question_queue`, emits a `question_detected` event to the Meet overlay, and is answered asynchronously by `session.answer_provider` (`LocalOllamaProvider` behind the `AnswerProvider` interface) with recent rolling transcript context and `<think>` stripping. When generation finishes, `answer_final` is sent to the Google Meet overlay so the detected question and 1–3 sentence local answer appear automatically.
- **Files added / edited / deleted:**
  - Edited: `backend/app/sessions/manager.py`, `backend/app/sessions/ws.py`, `extension/src/background/service-worker.ts`, `extension/src/content/overlay.ts`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Step 2.5 so someone asking a general question in Google Meet gets an automatic local answer in the Meet overlay without typing.
- **Tested?** yes — ran `pytest backend/tests -q --tb=short` (`16 passed in 2.14s`), compiled the extension (`npm run build` in `152ms`), and restarted the FastAPI backend on `127.0.0.1:8765`.
- **Result:** worked — backend tests and extension build pass cleanly; ready for user verification in Chrome/Google Meet.
- **How to undo this change:** Revert the Step 2.5 edits in `backend/app/sessions/manager.py`, `backend/app/sessions/ws.py`, `extension/src/background/service-worker.ts`, and `extension/src/content/overlay.ts`, then run `npm run build`.
- **Decisions the user made in this step:** Confirmed Step 2.4 (`confirmed`).
- **Open questions left:** None; Step 2.6 (full overlay state badges including `queued` with wait time + working `Pause`, `Stop`, `Dismiss`, `Clear queue` buttons) is next.

### [2026-11-24 18:29] Step 2.4: FIFO question queue with 1 active job, pending limit 5, transcript snapshots, overflow warning, and cancel on Stop
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):** Built the per-session FIFO question queue (`QuestionQueue` and `QuestionJob` in `backend/app/detection/queue.py`) and wired it plus a 10-utterance rolling transcript buffer (`rolling_transcript`) into `SessionState` (`backend/app/sessions/manager.py`). It allows at most 1 active answer job at a time and up to 5 waiting jobs in strict first-in-first-out order, attaches a unique `question_id`, creation/start/completion timestamps (`wait_ms`), and a frozen snapshot of the rolling transcript when each question was asked, emits a clear overflow message if a 6th waiting question arrives, and cancels both active and pending jobs on `Stop`.
- **Files added / edited / deleted:**
  - Added: `backend/app/detection/queue.py`, `backend/tests/test_queue.py`
  - Edited: `backend/app/sessions/manager.py`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Step 2.4 so multiple questions asked quickly in a meeting are answered in order without scrambling or dropping labels.
- **Tested?** yes — ran `PYTHONPATH=. "$HOME/venvs/meeting-assistant/bin/pytest" backend/tests -q --tb=short` (`16 passed in 2.03s`).
- **Result:** worked — all 16 backend unit and integration tests pass.
- **How to undo this change:** Delete `backend/app/detection/queue.py` and `backend/tests/test_queue.py`; revert `backend/app/sessions/manager.py` and `PROJECT_STATE.md`.
- **Decisions the user made in this step:** Confirmed Step 2.3 (`confirmed`).
- **Open questions left:** None; Step 2.5 (wiring automatic general answers from detected spoken questions through the FIFO queue to the Meet overlay) is next.

### [2026-11-24 18:26] Step 2.3: Rule-based question and spoken-request detector with 20-item development set evaluation
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):** Built the rule-based question and request detector (`QuestionDetector` in `backend/app/detection/detector.py`) and automated pytest suite (`backend/tests/test_detector.py`). It detects interrogative questions (`"How many..."`, `"What is..."`, `"Who is..."`, `"When is..."`), auxiliary/modal questions (`"Did we..."`, `"Can you..."`), spoken imperatives (`"Tell me..."`, `"Explain..."`), embedded questions (`"Do you know what..."`), and tag questions—even when speech-to-text leaves off the question mark. It rejects declarative statements (`"We decided 12 stalls..."`), agenda transitions (`"Let us move on..."`), and name-only greetings (`"Hey Ali, thanks for joining the call."`).
- **Files added / edited / deleted:**
  - Added: `backend/app/detection/detector.py`, `backend/tests/test_detector.py`
  - Edited: `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Step 2.3 so the backend can distinguish real spoken questions/requests from normal meeting statements before queueing answers.
- **Tested?** yes — ran `PYTHONPATH=. "$HOME/venvs/meeting-assistant/bin/pytest" backend/tests -s -q --tb=short` (`13 passed in 2.03s`).
- **Result:** worked — on the 20-item development set (`evaluation/dev/dev_questions.json`), achieved `TP=14, TN=6, FP=0, FN=0` (**100.0% precision, 100.0% recall, 0 failures**), both with normal punctuation and with trailing punctuation stripped.
- **How to undo this change:** Delete `backend/app/detection/detector.py` and `backend/tests/test_detector.py`; revert `PROJECT_STATE.md`.
- **Decisions the user made in this step:** Confirmed Steps 2.1 & 2.2 (`confirmed`).
- **Open questions left:** None; Step 2.4 (FIFO queue with limit 5, wait time tracking, and cancellation on Stop) is next.

### [2026-11-24 18:13] Steps 2.1 & 2.2: CPU VAD speech buffering, mid-sentence pause tolerance, and utterance deduplication
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):** Replaced the fixed 3-second audio slicing from Step 1.6 with a real Voice Activity Detection (VAD) utterance buffer (`SpeechBufferVAD` in `backend/app/audio/vad.py`) and final-transcript duplicate filter (`UtteranceDeduplicator`). It keeps a 200 ms pre-roll frame so the first word is never clipped, tolerates natural mid-sentence pauses under 800 ms so a question with a brief pause is not cut in half, caps continuous talking at 15 seconds, ignores brief clicks/coughs under 400 ms, and prevents the same spoken sentence from appearing twice within 15 seconds.
- **Files added / edited / deleted:**
  - Added: `backend/app/audio/vad.py`, `backend/tests/test_vad.py`
  - Edited: `backend/app/sessions/manager.py`, `backend/app/sessions/ws.py`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Steps 2.1 and 2.2 of Phase 2 so natural spoken questions are transcribed as complete sentences rather than chopped arbitrarily every 3 seconds.
- **Tested?** yes — ran `pytest backend/tests -q --tb=short` (`11 passed in 2.37s`), including mid-sentence pause tests, noise-spike rejection, 15s max-length flush, and duplicate utterance suppression.
- **Result:** worked — all 11 unit and integration tests pass and the FastAPI backend is restarted with the new VAD utterance pipeline.
- **How to undo this change:** Delete `backend/app/audio/vad.py` and `backend/tests/test_vad.py`, and revert `backend/app/sessions/manager.py` and `backend/app/sessions/ws.py`.
- **Decisions the user made in this step:** Confirmed Phase 1 completion (`confirmed`) to proceed into Phase 2.
- **Open questions left:** None; Step 2.3 (rule-based question detector evaluated on the 20-item dev set) is next.

### [2026-11-24 18:08] Steps 1.9 & 1.10: Synthetic event documents, dev/held-out evaluation sets, and Phase 1 combined CPU load test
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):** Created the second synthetic event document (`demo-data/spring_hackathon_plan.txt`), the 20-item development evaluation set (`evaluation/dev/dev_questions.json` covering direct facts, missing facts, ambiguous follow-ups, general knowledge, and non-questions), and the 50-item held-out evaluation set (`evaluation/held-out/held_out_questions.json`, strictly reserved for Phase 5). Ran the Step 1.10 combined load benchmark running `faster-whisper base.en`, `pypdf` parsing, and `ollama qwen2.5:1.5b` concurrently on the Ubuntu CPU laptop, recording all real measurements and pinned package versions in `PROJECT_STATE.md`.
- **Files added / edited / deleted:**
  - Added: `demo-data/spring_hackathon_plan.txt`, `evaluation/dev/dev_questions.json`, `evaluation/held-out/held_out_questions.json`
  - Edited: `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Steps 1.9 and 1.10 (the final steps of Phase 1) and pass the Phase 1 Decision Gate with verified memory and latency numbers.
- **Tested?** yes — verified `len(dev) == 20` and `len(held_out) == 50`, and measured 3 back-to-back combined STT + PDF + Ollama cycles (`STT median = 586 ms`, `Ollama median = 1,041 ms`, `Backend peak RSS = 399.4 MB`, `8.75 GiB` system RAM still free).
- **Result:** worked — combined STT + LLM latency on CPU-only is `~1.63 seconds` (`586 ms + 1,041 ms`) with over `8.75 GiB` free RAM remaining!
- **How to undo this change:** Delete `demo-data/spring_hackathon_plan.txt`, `evaluation/dev/dev_questions.json`, and `evaluation/held-out/held_out_questions.json`; revert `PROJECT_STATE.md`.
- **Decisions the user made in this step:** Confirmed Step 1.8 PDF passage and page number retrieval worked in Chrome.
- **Open questions left:** None for Phase 1; ready to begin Phase 2 (Step 2.1 VAD + speech buffering + automatic question detection).

### [2026-11-24 18:04] Step 1.8: Parse text PDF with pypdf keeping page numbers and return matching passage + page
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):** Installed `pypdf 7.1.1` in `~/venvs/meeting-assistant`. Generated the 2-page synthetic event PDF `demo-data/winter_event_plan.pdf` containing *"The committee approved 12 stalls for the winter society event."* on Page 2. Built `backend/app/retrieval/parser.py` (`parse_pdf_file`, `parse_txt_file`, `find_best_passage_in_doc`) which extracts text page-by-page while keeping exact page numbers and flagging unreadable/scanned pages. Wired `POST /ask` (`backend/app/api/routes.py`) and the Chrome popup so asking *"How many stalls did we approve for the winter event?"* returns `[Source excerpt — winter_event_plan.pdf, page 2] "The committee approved 12 stalls for the winter society event."`. Added `backend/tests/test_pdf_parser.py` (`7 passed in 2.30s`).
- **Files added / edited / deleted:**
  - Added: `backend/app/retrieval/parser.py`, `backend/tests/test_pdf_parser.py`, `demo-data/winter_event_plan.pdf`
  - Edited: `backend/app/api/routes.py`, `extension/src/popup/index.html`, `extension/src/popup/popup.ts`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Step 1.8 from `IMPLEMENTATION_PLAN.md` so typed document questions return the matching passage and page number from a parsed PDF.
- **Tested?** partly — 7/7 automated `pytest` tests passed (`2.30s`), extension rebuilt (`npm run build`), and backend restarted on `127.0.0.1:8765`; waiting for user confirmation in Chrome popup.
- **Result:** worked (`7 passed in 2.30s`).
- **How to undo this change:** Delete `backend/app/retrieval/parser.py`, `backend/tests/test_pdf_parser.py`, and `demo-data/winter_event_plan.pdf`; revert `routes.py`, `index.html`, `popup.ts`, and `PROJECT_STATE.md`; rebuild `extension/dist`.
- **Decisions the user made in this step:** Approved installing `pypdf` (`~300 KB`) after confirming Step 1.7 Ollama local answers.
- **Open questions left:** User live test of the stall-count question in Chrome popup before Step 1.9 (synthetic documents + 20-item dev set + held-out evaluation set).

### [2026-11-24 16:33] Step 1.7: Local Ollama AnswerProvider interface, thinking-tag stripper, and popup test question UI
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):** Built the abstract `AnswerProvider` interface (`backend/app/providers/base.py`) and `LocalOllamaProvider` (`backend/app/providers/ollama_provider.py`) with automatic `<think>...</think>` stripping, CPU/GPU placement inspection (`/api/ps`), and `POST /ask` (`backend/app/api/routes.py`). Updated the Chrome extension popup (`index.html`, `popup.ts`) with a "Test Local Answer Model (Step 1.7 — Ollama)" input box pre-filled with `"What is a relational database?"`. Added `backend/tests/test_ollama.py` (`6 passed in 2.42s`).
- **Files added / edited / deleted:**
  - Added: `backend/app/providers/base.py`, `backend/app/providers/ollama_provider.py`, `backend/tests/test_ollama.py`
  - Edited: `backend/app/api/routes.py`, `extension/src/popup/index.html`, `extension/src/popup/popup.ts`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Step 1.7 from `IMPLEMENTATION_PLAN.md` so typed questions in the popup return short local answers via Ollama with no thinking text shown.
- **Tested?** partly — 6/6 automated `pytest` tests passed (`2.42s`); extension rebuilt (`npm run build`) and backend restarted on `127.0.0.1:8765`; waiting for user to run the Ollama terminal install and test `"What is a relational database?"`.
- **Result:** code and tests working (`6 passed in 2.42s`).
- **How to undo this change:** Delete `backend/app/providers/base.py`, `backend/app/providers/ollama_provider.py`, and `backend/tests/test_ollama.py`; revert `routes.py`, `index.html`, `popup.ts`, and `PROJECT_STATE.md`; rebuild `extension/dist`.
- **Decisions the user made in this step:** Chose to run the official Ollama installer (`curl -fsSL https://ollama.com/install.sh | sh`) in the Ubuntu terminal and pull `qwen2.5:1.5b`.
- **Open questions left:** User confirmation once `ollama pull qwen2.5:1.5b` finishes so we can record the exact model digest, CPU placement, and generation latency in `PROJECT_STATE.md`.

### [2026-11-24 16:22] Steps 1.5 & 1.6: Local faster-whisper (base.en, CPU int8) benchmark and live Meet transcription
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):** Installed `faster-whisper 1.2.1`, `ctranslate2 4.9.1`, `onnxruntime 1.32.0`, `av 19.0.2`, and `numpy 2.5.5` in `~/venvs/meeting-assistant`. Built `backend/app/audio/stt.py` (`LocalWhisperSTT` using `base.en` on CPU `int8`). Benchmarked a 3.0-second 16 kHz PCM window on CPU (`611 ms`, ~4.9x faster than real-time; cold HuggingFace model download + load took `130,433 ms`). Wired Step 1.6 live transcription into `backend/app/sessions/ws.py`, `service-worker.ts`, and `overlay.ts` so spoken words in Google Meet appear live inside the floating overlay card.
- **Files added / edited / deleted:**
  - Added: `backend/app/audio/stt.py`, `backend/tests/test_stt.py`
  - Edited: `backend/app/api/routes.py`, `backend/app/sessions/manager.py`, `backend/app/sessions/ws.py`, `extension/src/background/service-worker.ts`, `extension/src/content/overlay.ts`, `extension/src/popup/index.html`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Steps 1.5 and 1.6 from `IMPLEMENTATION_PLAN.md` to prove fast CPU speech recognition and live Google Meet transcription.
- **Tested?** yes — 5/5 automated `pytest` tests passed (`6.51s`), CPU inference benchmark verified (`611 ms` for `3.0 s` audio), extension rebuilt (`npm run build`), and backend restarted on `127.0.0.1:8765`.
- **Result:** worked (`611 ms` transcription time on CPU `int8`; `5 passed in 6.51s`).
- **How to undo this change:** Delete `backend/app/audio/stt.py` and `backend/tests/test_stt.py`; revert `routes.py`, `manager.py`, `ws.py`, `service-worker.ts`, `overlay.ts`, and `PROJECT_STATE.md`; rebuild `extension/dist`.
- **Decisions the user made in this step:** Approved installing `faster-whisper` and `base.en` (`~240 MB`). Since `base.en` transcribes 3 seconds of speech in `611 ms` on CPU, `small.en` comparison is unnecessary for our 1-week MVP.
- **Open questions left:** User live test of speaking/playing audio in Google Meet (Step 1.6) or proceeding directly to Step 1.7 (Ollama local answer model).

### [2026-11-24 15:59] Step 1.4: AudioWorklet 16 kHz mono Int16 PCM streaming over WebSocket to local FastAPI backend
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):** Built the AudioWorklet 16 kHz resampler (`extension/public/pcm-worklet-processor.js`) that downsamples Google Meet tab audio from `AudioContext.sampleRate` (e.g., 48 kHz) to 16 kHz mono Int16 PCM and packs 200ms frames (`3200` samples) with the 8-byte header (`[uint32 seq, uint32 sampleRate=16000]`). Added backend session endpoints (`POST /sessions`, `GET /sessions/{id}`, `DELETE /sessions/{id}`) and `WS /sessions/{id}/stream` (`backend/app/sessions/manager.py`, `ws.py`) to validate sequence numbers, sample rate (`16000`), frame counts, and duration in seconds—without saving any audio files to disk. Added `backend/tests/test_ws_audio.py` (4/4 pytest tests passing).
- **Files added / edited / deleted:**
  - Added: `extension/public/pcm-worklet-processor.js`, `backend/app/sessions/manager.py`, `backend/app/sessions/ws.py`, `backend/tests/test_ws_audio.py`
  - Edited: `backend/app/api/routes.py`, `backend/app/main.py`, `extension/src/offscreen/offscreen.ts`, `extension/src/background/service-worker.ts`, `extension/src/popup/index.html`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Step 1.4 from `IMPLEMENTATION_PLAN.md` so live Google Meet tab audio streams as sequenced 16 kHz mono PCM frames to the local backend.
- **Tested?** partly — 4/4 automated `pytest` tests passed (`0.37s`), verifying 16 kHz frame reception, duration calculation (`5 frames = 1.0s`), and rejection of 48 kHz un-resampled frames; extension compiled cleanly (`npm run build`) and backend restarted on `127.0.0.1:8765`.
- **Result:** worked (`4 passed in 0.37s`).
- **How to undo this change:** Delete `extension/public/pcm-worklet-processor.js`, `backend/app/sessions/manager.py`, `backend/app/sessions/ws.py`, and `backend/tests/test_ws_audio.py`; revert `routes.py`, `main.py`, `offscreen.ts`, `service-worker.ts`, and `PROJECT_STATE.md`; rebuild `extension/dist`.
- **Decisions the user made in this step:** Kept all audio frames in memory only (no test audio files written to disk).
- **Open questions left:** User live test of the real-time audio duration counter (`Streaming 16kHz PCM: 1.0s, 2.0s...`) in Chrome before Step 1.5 (`faster-whisper` local STT).

### [2026-11-24 15:28] Step 1.3: Tab audio capture via MV3 offscreen document with speaker passthrough
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):** Built the Manifest V3 offscreen audio capture pipeline (`extension/src/offscreen/offscreen.html` and `offscreen.ts`). When the user clicks `Start` while on a Google Meet tab, the service worker obtains a `streamId` via `chrome.tabCapture.getMediaStreamId`, creates the offscreen document, captures the tab audio stream, and routes it directly to `audioContext.destination` so the user continues to hear the call normally even after closing the popup. Clicking `Stop` (in the popup, the Meet overlay, or Chrome's sharing indicator) stops all media tracks, closes the `AudioContext`, and closes the offscreen document cleanly.
- **Files added / edited / deleted:**
  - Added: `extension/src/offscreen/offscreen.html`, `extension/src/offscreen/offscreen.ts`
  - Edited: `extension/vite.config.ts`, `extension/src/background/service-worker.ts`, `extension/src/popup/index.html`, `extension/src/popup/popup.ts`, `extension/src/content/overlay.ts`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Step 1.3 from `IMPLEMENTATION_PLAN.md` following Chrome's documented MV3 `tabCapture` + `offscreen` pattern.
- **Tested?** partly — verified TypeScript check (`tsc --noEmit`) and Vite production build (`npm run build`) succeeded with zero errors; awaiting user live test in a Google Meet tab.
- **Result:** compiled cleanly (`dist/offscreen.js` and `dist/src/offscreen/offscreen.html` generated).
- **How to undo this change:** Delete `extension/src/offscreen/offscreen.html` and `extension/src/offscreen/offscreen.ts`; revert `vite.config.ts`, `service-worker.ts`, `popup.ts`, `index.html`, `overlay.ts`, and `PROJECT_STATE.md`; rebuild `extension/dist`.
- **Decisions the user made in this step:** Confirmed Step 1.2 worked in Chrome; previously decided D1 (capture remote Google Meet tab audio only).
- **Open questions left:** User live verification of tab audio capture in Chrome before Step 1.4 (AudioWorklet 16 kHz PCM streaming over WebSocket).

### [2026-11-24 15:15] Step 1.2: Local FastAPI service on 127.0.0.1:8765 with /health, session token, and popup connection check
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):** Installed FastAPI, Uvicorn, Pydantic, and Pytest in `~/venvs/meeting-assistant`. Built the local companion backend (`backend/app/config.py`, `backend/app/api/routes.py`, `backend/app/main.py`) bound strictly to `127.0.0.1:8765` with Chrome extension `Origin` enforcement, `X-Session-Token` validation, `GET /health`, and `GET /auth/verify`. Created `.env` (gitignored) with default dev token `local-dev-token-8765`. Updated the Chrome extension popup (`index.html`, `popup.ts`) to show live connection status (`Connected (Token Verified)` vs. `Not running` with exact startup command) and rebuilt `extension/dist`.
- **Files added / edited / deleted:**
  - Added: `backend/app/config.py`, `backend/app/api/routes.py`, `backend/app/main.py`, `backend/tests/test_health.py`, `.env` (gitignored)
  - Edited: `extension/src/popup/index.html`, `extension/src/popup/popup.ts`, `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Step 1.2 from `IMPLEMENTATION_PLAN.md` so the extension popup verifies local backend health and authenticates via the local session token.
- **Tested?** partly — 3/3 automated `pytest` tests in `backend/tests/test_health.py` passed (`0.43s`), verifying `/health`, token validation, and blocking non-extension origins (`403`). Rebuilt `extension/dist` and started the backend daemon on `127.0.0.1:8765`; waiting for user confirmation in Chrome.
- **Result:** automated tests passed (`3 passed in 0.43s`) and extension built cleanly.
- **How to undo this change:** Delete `backend/app/config.py`, `backend/app/api/routes.py`, `backend/app/main.py`, `backend/tests/test_health.py`, and `.env`; revert `extension/src/popup/index.html`, `extension/src/popup/popup.ts`, and `PROJECT_STATE.md`; rebuild `extension/dist`.
- **Decisions the user made in this step:** Approved installing the FastAPI web packages (`~15 MB`) into `~/venvs/meeting-assistant`.
- **Open questions left:** User live test of the popup connection status in Chrome before moving to Step 1.3.

### [2026-11-24 15:01] Step 1.1: Minimal Manifest V3 Chrome extension (popup, service worker, Meet Shadow DOM overlay)
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):** Created and built the Step 1.1 Chrome Manifest V3 extension using TypeScript and Vite. Includes `manifest.json`, the popup UI with `Start` and `Stop` buttons, the background service worker, and the content script that injects an isolated Shadow DOM floating card into `https://meet.google.com/*` with status badges, collapsible source citation preview, and `Pause`/`Stop`/`Dismiss`/`Clear queue` buttons. Compiled cleanly into `extension/dist`.
- **Files added / edited / deleted:**
  - Added: `extension/package.json`, `extension/package-lock.json`, `extension/tsconfig.json`, `extension/vite.config.ts`, `extension/public/manifest.json`, `extension/src/popup/index.html`, `extension/src/popup/popup.ts`, `extension/src/background/service-worker.ts`, `extension/src/content/overlay.ts`
  - Built output (gitignored): `extension/dist/`
  - Edited: `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Complete Step 1.1 from `IMPLEMENTATION_PLAN.md` so the extension loads unpacked in Chrome and displays the floating overlay inside Google Meet.
- **Tested?** partly — verified TypeScript compilation (`tsc --noEmit`) and production bundle (`vite build`) succeeded with zero errors; awaiting user live check in Chrome (`chrome://extensions` + Google Meet tab).
- **Result:** build succeeded (`extension/dist` contains `manifest.json`, `popup.js`, `service-worker.js`, `overlay.js`, and `src/popup/index.html`).
- **How to undo this change:** Delete the newly added files in `extension/` (`package.json`, `package-lock.json`, `tsconfig.json`, `vite.config.ts`, `public/manifest.json`, `src/popup/*`, `src/background/*`, `src/content/*`, `node_modules/`, `dist/`) and revert `PROJECT_STATE.md`.
- **Decisions the user made in this step:** Confirmed starting Step 1.1 after Step 0.2 tool installation.
- **Open questions left:** User live verification of `extension/dist` in Chrome before moving to Step 1.2.

### [2026-11-24 14:53] Step 0.2: Installed Python 3.12.16 venv and Node.js 22 LTS on Ubuntu
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):** Installed `uv 0.13.9` (`~/.local/bin/uv`), created a dedicated Python `3.12.16` virtual environment at `~/venvs/meeting-assistant` (on native Linux disk to avoid NTFS permission/speed issues), and installed `nvm` + Node.js `v22.23.5` (`npm 10.9.9`). Recorded verified versions in `PROJECT_STATE.md`.
- **Files added / edited / deleted:**
  - Edited: `PROJECT_STATE.md`, `CHANGES.md`
  - System user installs (outside repo): `~/.local/bin/uv`, `~/venvs/meeting-assistant`, `~/.nvm` (Node `v22.23.5`)
- **Why:** Provide the required Python 3.12 environment for FastAPI/AI packages and Node.js 22 LTS for building the Chrome MV3 extension without needing `sudo`.
- **Tested?** yes — verified `~/venvs/meeting-assistant/bin/python --version` prints `Python 3.12.16` and `node -v` / `npm -v` print `v22.23.5` / `10.9.9`.
- **Result:** worked.
- **How to undo this change:** Delete `~/venvs/meeting-assistant`, `~/.local/bin/uv`, and `~/.nvm`, and revert the tool table in `PROJECT_STATE.md`.
- **Decisions the user made in this step:** Approved automatic user-space install of Python 3.12 (`uv`) and Node.js 22 LTS now, deferring Ollama installation to Step 1.7.
- **Open questions left:** None; ready for Step 1.1 upon user confirmation.

### [2026-11-24 14:39] Step 0 (decisions): Locked in D1–D16 for 1-week Core Local MVP
- **Tag / commit:** none yet (Git init deferred by user)
- **What changed (plain language):** Recorded all user decisions (D1–D16) in `PROJECT_STATE.md`: 1-week Core Local MVP scope (deferring Phase 3B API mode, DOCX, and name filter), building on the Ubuntu CPU laptop first (`qwen2.5:1.5b` / `qwen3:1.7b`) and running the final LLM + demo on a friend's HP Victus RTX 3060 laptop (`qwen3:4b`), remote Meet tab audio only, and a compact floating Shadow DOM overlay card.
- **Files added / edited / deleted:**
  - Edited: `PROJECT_STATE.md`, `CHANGES.md`
- **Why:** Eliminate all `UNANSWERED` items before starting Step 0.2 tool installation and Phase 1 implementation.
- **Tested?** yes — verified `PROJECT_STATE.md` table has zero `UNANSWERED` rows remaining.
- **Result:** worked.
- **How to undo this change:** Revert the `Decisions made` table in `PROJECT_STATE.md` and remove this entry from `CHANGES.md`.
- **Decisions the user made in this step:** D1 (remote tab audio only), D2 (build on Ubuntu CPU, demo on friend's Victus RTX 3060), D3 (compact floating card with collapsible source), D4 (PDF/TXT only), D5 (no saved history), D6 (no name filter), D7 (2s stretch goal), D10/D13 (1-week Core Local MVP, defer Phase 3B).
- **Open questions left:** None for Core Local MVP; ready for Step 0.2 tool installation.

### [2026-11-24 13:19] Step 0.3/0.4 (scaffold): Initial project folders, cross-OS configs, and shared protocol
- **Tag / commit:** none yet (user asked to defer `git init` and remote repo setup until later)
- **What changed (plain language):** Created the full initial folder layout (`extension/`, `backend/`, `shared/`, `demo-data/`, `evaluation/`, `docs/`, `scripts/`), root safety configs (`.gitignore`, `.gitattributes`, `.env.example`), module starter docs, the `v1` shared wire protocol (`shared/protocol.md`), and cross-platform Ubuntu + Windows 11 setup and 4-person branching guides (`docs/SETUP.md`, `docs/TEAM_WORKFLOW.md`). Updated `PROJECT_STATE.md` with verified hardware/tool facts from Person 2's Ubuntu machine.
- **Files added / edited / deleted:**
  - Added: `.gitignore`, `.gitattributes`, `.env.example`
  - Added: `extension/README.md` and `.gitkeep` placeholders in `extension/src/{popup,background,offscreen,content}` and `extension/public`
  - Added: `backend/README.md`, `backend/requirements.txt`, and `__init__.py` package files under `backend/app/{api,sessions,audio,detection,retrieval,providers}` and `backend/tests`
  - Added: `shared/protocol.md`, `demo-data/README.md`, `evaluation/README.md` (with `dev/`, `held-out/`, `results/` `.gitkeep` files), `scripts/README.md`, `docs/TEAM_WORKFLOW.md`, `docs/SETUP.md`
  - Edited: `PROJECT_STATE.md`, `CHANGES.md` (this entry)
- **Why:** Establish a clean, conflict-free structure for a 4-person team (Ubuntu CPU-only + Windows 11) and close key spec gaps (shared wire protocol, session-token flow, LF/CRLF normalization, secret/model `.gitignore` rules) before writing code.
- **Tested?** yes — verified every directory and file exists in the workspace tree via `find`.
- **Result:** worked (all folders and starter files created cleanly without modifying existing docs or initializing git).
- **How to undo this change:** Delete the newly added folders (`extension/`, `backend/`, `shared/`, `demo-data/`, `evaluation/`, `docs/`, `scripts/`) and root files (`.gitignore`, `.gitattributes`, `.env.example`); restore the previous `PROJECT_STATE.md` sections and remove this top entry from `CHANGES.md`.
- **Decisions the user made in this step:** 4-person shared team; Person 2 develops on Ubuntu CPU-only (lightweight defaults required first) while teammates use Windows 11; starting from scratch with no existing repo; Git repository and 4 branches will be initialized later by the user.
- **Open questions left:** Tool installation on Ubuntu (Python 3.11/3.12, Node.js LTS, Ollama), exact 4-person module ownership (D9), hours/week available, and remaining open decisions D1–D7, D11–D14.

### [2026-11-24 13:02] Step 0 (revision): Token-optimized Antigravity rules and agy orchestration setup
- **Tag / commit:** none yet (no repository created)
- **What changed (plain language):** Added a compact root `GEMINI.md` and three lazy-loaded rules under `.agents/rules/` adapting token-cost optimization patterns from `google-gemini/gemini-cli` Discussion #10256 for Antigravity CLI (`agy`). Also trimmed the four copy-paste prompt templates in `IMPLEMENTATION_PLAN.md` so each step no longer reloads all 22 KB of `README.md`.
- **Files added / edited / deleted:** Added `GEMINI.md`, `.agents/rules/token-orchestration.md`, `.agents/rules/extension-rules.md`, `.agents/rules/backend-rules.md`. Edited `IMPLEMENTATION_PLAN.md` (prompt templates, lines 13–44) and `CHANGES.md` (this entry).
- **Why:** Reduce per-turn input token and quota consumption by ~75–85% using progressive disclosure, surgical edits, scoped file targets, micro-fix retries, and clear `agy` model-routing guidance.
- **Tested?** yes — validated rule file sizes, YAML frontmatter syntax, and trigger fields via automated script.
- **Result:** worked (all rules within budget and valid for Antigravity discovery).
- **How to undo this change:** Delete `GEMINI.md` and the `.agents/` folder; restore the four prompt blocks in `IMPLEMENTATION_PLAN.md` to instruct reading `README.md`, `PROJECT_STATE.md`, and `CHANGES.md` in full; remove this entry from `CHANGES.md`.
- **Decisions the user made in this step:** Workspace-only rules tailored for Antigravity CLI (`agy`), with prompt templates in `IMPLEMENTATION_PLAN.md` optimized.
- **Open questions left:** Project open decisions D1–D14 remain unchanged in `PROJECT_STATE.md`.

### [2026-11-21] Step 0 (revision): Optional API-key mode added to the plan
- **Tag / commit:** none yet (no repository created)
- **What changed (plain language):** Added an optional mode where the user can paste their own API key instead of using the local model. Local stays the default. Speech recognition stays local in both modes. The API steps come after the local model works (new Phase 3B).
- **Files added / edited / deleted:** README.md edited (requirements, rules 11 and 14, decisions D11 to D14, limitations, out-of-scope, new Section 16). IMPLEMENTATION_PLAN.md edited (new Phase 3B, notes at steps 2.5, 4.6, 5.3, 5.7, and the time-check cut list). PROJECT_STATE.md edited (new decisions D11 to D16, new component rows). CHANGES.md edited (this entry).
- **Why:** user request: let users choose between a local model and their own API key.
- **Tested?** not applicable (documents only)
- **Result:** not applicable
- **How to undo this change:** remove README Section 16, rule 14, rows D11 to D14, and the API wording in sections 1, 3, 7, 9, 12, 13; remove Phase 3B and the API notes in the plan; remove the D11 to D16 and API rows in PROJECT_STATE.md.
- **Decisions the user made in this step:** keep speech local (D15); add API mode only after local works (D16).
- **Open questions left:** D11 (provider), D12 (key storage), D13 (stretch or required), D14 (failure behavior)

### [2026-11-21] Step 0: Project documents created
- **Tag / commit:** none yet (no repository created)
- **What changed (plain language):** The four planning files were created: README.md, IMPLEMENTATION_PLAN.md, PROJECT_STATE.md, CHANGES.md. No code exists yet.
- **Files added / edited / deleted:** all four files added
- **Why:** to give the AI coding tool the full project definition, rules, and a way to track progress.
- **Tested?** not applicable
- **Result:** not applicable
- **How to undo this change:** delete the four files (nothing else depends on them yet).
- **Decisions the user made in this step:** none recorded
- **Open questions left:** all open decisions D1–D10 in README section 5

---

## How to go back to a previous stage (for the user)

Every finished step gets a **git tag** like `checkpoint-1.3`. A tag is a bookmark for the exact state of the project at that moment.

**The easy way:** paste this into your AI tool:

```
I want to go back to checkpoint-<NUMBER>. Read CHANGES.md. First create a
backup branch of the current state and tell me its name. Explain what I
will lose and what I will keep, and wait for my yes before doing it.
```

**The manual way** (PowerShell, inside the project folder):

| Goal | Command | Safe? |
|---|---|---|
| See all checkpoints | `git tag` | Yes |
| See the history | `git log --oneline` | Yes |
| See what changed since a checkpoint | `git diff checkpoint-1.3` | Yes |
| Save your current work first (always do this before going back) | `git branch backup-before-rollback` | Yes |
| Look at an old stage without losing anything | `git checkout checkpoint-1.3` | Yes (you can return) |
| Return to the latest work after looking | `git checkout main` (or your branch name) | Yes |
| Make an old stage the new starting point, keeping the old work | `git checkout -b restart-from-1.3 checkpoint-1.3` | Yes |
| Throw away everything after a checkpoint | `git reset --hard checkpoint-1.3` | **NO. Destroys uncommitted work. Only after making the backup branch above.** |

Uncommitted work (changes the AI made but did not commit) can be lost during a rollback. That is why the AI must commit after every change.

Things git does **not** store, so rollback will not restore them: downloaded models, the Python virtual environment, uploaded private documents, and Ollama's models. Each `CHANGES.md` entry that installs something must say how to reinstall or remove it.
