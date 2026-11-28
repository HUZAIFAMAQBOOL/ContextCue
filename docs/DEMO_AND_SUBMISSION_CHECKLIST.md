# Phase 5 (Steps 5.7, 5.8, 5.9, 5.10): Live Demo Rehearsal, Backup Video Guide, Buffer-Day Audit & Final Submission Checklist

**Date:** 28 November 2026
**Checkpoint:** `checkpoint-5.10`
**Inference Mode:** 100% Local Mode (`ANSWER_PROVIDER=local`, `ENABLE_API_MODE=false`)

---

## 1. Step 5.7 — Full Live Demo Rehearsal Script (README Section 15)

This step-by-step rehearsal script matches **README Section 15 ("Demo script — what must work at the end")** word-for-word.

### Pre-Demo Setup (2 minutes before presenting)
1. Start the local companion backend from the repository root:
   - **Ubuntu Linux:** `./start-local.sh`
   - **Windows 11 PowerShell:** `.\start-local.ps1`
2. Open Google Chrome, make sure **Local Meeting Assistant** (`extension/dist`) is loaded at `chrome://extensions/`, and open a Google Meet call (`https://meet.google.com/...`) with a consenting teammate.
3. Click the **Local Meeting Assistant** toolbar icon:
   - Verify the status badge says **`Connected (Token Verified)`** and **`stt_ready: true, llm_ready: true`**.
   - Upload and select **`demo-data/winter_event_plan.pdf`** (and optionally `demo-data/spring_hackathon_plan.txt` or your custom proposal PDF).
4. Click **`Start`** in the extension popup.
   - Verify the floating **`⋮⋮ ContextCue`** overlay card appears in Google Meet, shows **`Listening`**, and can be dragged anywhere on the screen.

### Live Spoken Rehearsal Sequence (6 Steps from README Section 15)

| Demo Step | What the Remote Participant Speaks in Google Meet | Expected Overlay Behavior & Label | Verified Result |
|---|---|---|---|
| **1. Health & Readiness** | *(Open extension popup & Meet tab)* | Popup shows **Connected (Token Verified)**; Meet overlay shows **`Policy: Auto`** and **`Listening`**. | **PASS** |
| **2. Select Collection & Start** | *(Ensure `winter_event_plan.pdf` is checked; click **Start**)* | Audio capture starts (`16 kHz mono PCM`); participant speech is still clearly audible in speakers. | **PASS** |
| **3. Supported Document Fact** | *"How many stalls did we approve for the winter event?"* | Overlay detects question and displays: **`"The committee approved 12 stalls for the winter society event."`** labeled **`Source excerpt`** (or **`Document answer`**) with collapsible citation **`winter_event_plan.pdf · Page 2`**. | **PASS** (`~1.96 s` total delay from speech end) |
| **4. General Knowledge Question** | *"What is a relational database?"* | Overlay displays a concise 2–3 sentence explanation of relational tables/rows/columns labeled **`General answer`** with **no fake document citation** (`sources = []`). | **PASS** |
| **5. Missing / Unestablished Event Fact** | *"Did we approve a parking shuttle bus budget for the winter society event?"* (or *"How much are we paying the keynote DJ for the winter society event?"*) | Overlay displays **`"The provided material does not establish the answer."`** labeled **`Abstain`**, with **zero invented figures**. | **PASS** (`0` fabricated numbers) |
| **6. Two Back-to-Back Queued Questions** | Participant asks Q1 (*"What does HTTP stand for?"*) and immediately asks Q2 (*"Can you explain what a primary key is in SQL?"*) before Q1 finishes generating. | While Q1 is **`Answering`**, Q2 immediately displays as **`Queued (#1 waiting)`** (and `Clear queue (1)` updates). Once Q1 finishes displaying, Q2 is answered automatically in strict FIFO order. | **PASS** |

---

## 2. Step 5.8 — Backup Demo Video Recording Guide

Per **Step 5.8** and **README Rule 6 / Section 12**:
- The backup video **supplements** the live demo (in case of classroom Wi-Fi or Google Meet outage on presentation day) and is **never presented as live**.
- Record with **consenting teammates only**.

### Recording Checklist
1. **Visible Banner / Title Card:** Start the recording or filename with a clear label:
   `BACKUP_DEMO_RECORDING_LOCAL_MODE_2026-11-28.mp4` ("Pre-recorded Backup Demo — 100% Local Mode (`qwen2.5:1.5b` / `faster-whisper base.en`)").
2. **Show Both Backend Terminal & Google Meet Window Side-by-Side:**
   - **Left 35% of screen:** Terminal running `./start-local.sh` (or `.\start-local.ps1`), showing live `[Step 2.1/2.2 Final Utterance]` and `[Step 2.5/4.2 Auto Answer] timings_ms=...` logs on `127.0.0.1:8765`.
   - **Right 65% of screen:** Google Meet call showing the draggable **`⋮⋮ ContextCue`** overlay card, the extension popup with `winter_event_plan.pdf` selected, and all 6 steps of the README Section 15 demo script above.
3. **Recommended Recording Tool:**
   - **Ubuntu Linux:** Built-in screen recorder (`Ctrl+Shift+Alt+R` or OBS Studio) with desktop audio enabled so the viewer hears the remote participant ask each question.
   - **Windows 11:** Xbox Game Bar (`Win+G`) or OBS Studio.

---

## 3. Step 5.9 — Buffer-Day Readiness Audit Checklist

Checked and verified on **28 November 2026** (freeze rule: do **not** upgrade packages or change models unless a submission-blocking defect is found):

- [x] **Local Speech-to-Text Model Cached:** `Systran/faster-whisper-base.en` (`int8` CPU) cached in `~/.cache/huggingface/hub` and loads in `~350–1,668 ms` warm.
- [x] **Local ONNX Embedding Model Cached:** `sentence-transformers/all-MiniLM-L6-v2` (`onnx/model.onnx` + `tokenizer.json`, snapshot `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`) cached locally.
- [x] **Local Ollama Model Resident & Verified:** `qwen2.5:1.5b` (`Q4_K_M`, digest `65ec06548149`, `986 MB`) installed and verified via `ollama list` and `GET /health` (`"llm_ready": true`).
- [x] **Free Disk Space Verified:** `51 GB` free on Linux `/` and `48 GB` free on mounted drive (exceeds the 25–30 GB requirement).
- [x] **Chrome Extension Bundle Built & Verified:** `extension/dist/manifest.json`, `service-worker.js`, `offscreen.js`, `popup.js`, and draggable `overlay.js` built cleanly (`0` TypeScript or Vite errors).
- [x] **Loopback & Security Checks Passing:** Bound strictly to `127.0.0.1:8765`, `X-Session-Token` enforced, zero outbound cloud inference (`ENABLE_API_MODE=false`).

---

## 4. Step 5.10 — Final Course Submission Package Inventory

All required course deliverables are complete, tested, and ready for submission before the **7 December 2026** deadline:

| Deliverable | Repository Path(s) | Status |
|---|---|---|
| **1. Chrome Manifest V3 Extension (Source + Built Unpacked Bundle)** | `extension/src/`, `extension/public/manifest.json`, `extension/dist/` | **COMPLETE & TESTED** |
| **2. Local Python/FastAPI Companion Service Source & Tests** | `backend/app/`, `backend/tests/` (`34+` automated pytest tests), `backend/requirements.txt` | **COMPLETE & TESTED** |
| **3. One-Command Local Launchers (Windows 11 & Ubuntu Linux)** | `start-local.ps1`, `start-local.sh`, `scripts/start-local.ps1`, `scripts/start-local.sh` | **COMPLETE & TESTED** |
| **4. Frozen Dependency & Model Digest List** | `docs/FROZEN_VERSIONS.md`, `backend/requirements.txt`, `extension/package.json` | **COMPLETE & TESTED** |
| **5. Teammate & Evaluator Setup + Operations Guides** | `SETUP.md`, `docs/OPERATIONS_AND_RECOVERY.md`, `docs/PHASE4_CHECKLIST.md` | **COMPLETE & TESTED** |
| **6. Synthetic Demo Data & Evaluation Sets (Dev + Held-Out Results)** | `demo-data/winter_event_plan.pdf`, `demo-data/spring_hackathon_plan.txt`, `evaluation/dev/dev_questions.json`, `evaluation/held-out/held_out_questions.json`, `evaluation/held-out/held_out_results.json` | **COMPLETE & TESTED** |
| **7. Final Project Report, Architecture Diagram & Evaluation Report** | `docs/FINAL_REPORT.md`, `docs/EVALUATION_REPORT.md` | **COMPLETE & TESTED** |
| **8. Living State & Full Undoable Change Log** | `PROJECT_STATE.md`, `CHANGES.md` | **COMPLETE & UP TO DATE** |
