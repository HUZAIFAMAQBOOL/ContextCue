# Phase 5 (Step 5.5): User Operations & Recovery Guide — Documents, Unsupported Files, and Failure Recovery

**Date:** 28 November 2026
**Checkpoint:** `checkpoint-5.5`
**Scope:** Step-by-step operator instructions for uploading, selecting, replacing, and deleting documents, understanding unsupported file messages, and recovering from a stopped backend or missing Ollama model.

---

## 1. Document Management Flow (Upload, Select/Deselect, Replace, Delete)

ContextCue indexes your documents **locally before or during a meeting** using a hybrid index (`SQLite FTS5 BM25 keyword search` + `ONNX CPU all-MiniLM-L6-v2 384-dim semantic embeddings` + `Reciprocal Rank Fusion`). Uploaded documents are persisted locally in `.local_docs/` so they remain available across restarts until you delete them.

### 1.1 Uploading a Document (`.pdf`, `.docx`, `.txt`)

You have **three convenient ways** to upload a document:

1. **Directly inside the Google Meet Floating Overlay:**
   - On any open `https://meet.google.com/*` tab, click the **`Add document`** button in the top bar of the floating `ContextCue` card.
   - Choose a text-based `.pdf`, `.docx`, or `.txt` file from your computer (for example, `demo-data/winter_event_plan.pdf` or `demo-data/spring_hackathon_plan.txt`).
   - A green banner appears inside the overlay:
     `Document ready: winter_event_plan.pdf (2 page(s), v1)`
2. **From the Chrome Extension Popup:**
   - Click the **Local Meeting Assistant** icon in your Chrome toolbar.
   - Under **Meeting Documents**, click **`Choose File`** (or **`+ Add File`** to open a persistent uploader tab on Linux where system file dialogs close extension popups).
   - Select your `.pdf`, `.docx`, or `.txt` file and click **`Upload`**.
3. **Via Command Line (`curl`):**
   ```bash
   curl -X POST http://127.0.0.1:8765/documents \
     -H "X-Session-Token: local-dev-token-8765" \
     -F "file=@demo-data/winter_event_plan.pdf"
   ```

### 1.2 Selecting and Deselecting Documents (Active Collection Scoping)

- Every uploaded file appears in the extension popup's **Meeting Documents** list with a **checkbox**, its **page count**, **chunk count**, and **version badge (`v1`, `v2`, ...)**.
- **Checked (`selected = true`, default on upload):** The document's chunks are included in hybrid retrieval and Whisper vocabulary hints.
- **Unchecked (`selected = false`):** The document is **100% excluded** from both FTS5 keyword search and semantic vector search. Use this when you have multiple event/project documents uploaded and want the assistant to answer strictly from one specific document without deleting the others.

### 1.3 Updating / Replacing a Document (Automatic Versioning `v1 -> v2`)

- If you upload a revised file with the **same filename** (e.g., `winter_event_plan.pdf`), ContextCue automatically:
  1. Purges all old `v1` chunks and embeddings from memory and SQLite FTS5.
  2. Parses and indexes the new file as **`v2`** (incrementing the collection version).
  3. Cites the new version (`v2`) on all subsequent answers so stale numbers from `v1` never leak.

### 1.4 Deleting a Document

- In the extension popup's **Meeting Documents** list, click the **`Delete`** (`×`) button next to any document.
- This immediately removes the file from `.local_docs/`, deletes all of its chunks from SQLite FTS5, and purges its embedding vectors from memory.

---

## 2. Unsupported Files & Expected Error Messages

ContextCue validates every uploaded file before indexing and returns a clear, actionable message (never a server crash):

| Unsupported Case | What Happens / HTTP Status | Exact Message Shown to User | How to Fix |
|---|---|---|---|
| **Wrong file extension** (e.g., `.png`, `.jpg`, `.xlsx`, `.zip`, `.pptx`) | Rejected (`HTTP 400 Bad Request`) | `Unsupported file format '.png'. Only text-based .pdf, .docx, and .txt files are supported.` | Export or save your slides/spreadsheet as a text-based `.pdf`, `.docx`, or `.txt` file first. |
| **Scanned / image-only PDF or blank file** (0 extractable text characters) | Rejected (`HTTP 400 Bad Request`) | `No readable text found in 'scanned_flyer.pdf'. Scanned PDFs / OCR are not supported.` | Use a text-based PDF (where text can be highlighted/copied) or copy the text into a `.txt` / `.docx` file. |
| **Corrupted / invalid PDF or DOCX binary** | Rejected (`HTTP 400 Bad Request`) | `Could not read PDF file 'broken.pdf': ...` | Re-export the PDF or DOCX file from your editor. |
| **Partially scanned PDF** (some pages have text, some pages are images) | Accepted (`HTTP 200 OK`) with warning metadata | Indexed readable pages normally; reports skipped image-only page numbers in `unreadable_pages` (e.g., `unreadable_pages: [3]`). | No action required for readable pages; add text for image-only pages if needed. |
| **File larger than 25 MB** (`MAX_UPLOAD_MB=25`) | Rejected (`HTTP 413 Payload Too Large`) | `File too large. Maximum upload size is 26214400 bytes.` | Split or compress the PDF below 25 MB before uploading. |

---

## 3. Step-by-Step Failure Recovery Guide

### Scenario A — Backend Service is Not Running or Disconnected Mid-Meeting

**What you see:**
- In the extension popup: Status badge shows **`Not Running (Offline)`** with instructions to start the companion app.
- In the Google Meet overlay (if disconnected mid-call): Status pill turns red (`Disconnected`) and displays:
  `Companion service connection lost.`

**How to recover (takes ~3 seconds):**
1. Open a terminal (Ubuntu Bash or Windows 11 PowerShell) in the project root folder (`/home/hp/Downloads/ContextCue-main`) and run the one-command launcher:
   - **Ubuntu Linux:**
     ```bash
     ./start-local.sh
     ```
   - **Windows 11 PowerShell:**
     ```powershell
     .\start-local.ps1
     ```
2. Wait 2 seconds for the terminal banner:
   `Local Meeting Assistant — Backend Service Ready (Listening on: http://127.0.0.1:8765)`
3. Open the extension popup (it will show **`Connected (Token Verified)`**) and click **`Start`** to resume capturing Google Meet audio with a clean session state (no duplicate or stale answers).

---

### Scenario B — Local Ollama Service is Stopped or the Model (`qwen2.5:1.5b`) is Missing

**What you see:**
- `/health` reports `"llm_ready": false`.
- **Graceful Degradation Built In:**
  - If you ask a **supported document question** in `Auto` or `Doc-only` mode while Ollama is offline, ContextCue **still answers your question** by automatically falling back to `mode="source_excerpt"` (returning the top retrieved passage, filename, and page number directly from the hybrid index!).
  - If you ask a **general knowledge question** (or are in `Gen-only` mode) while Ollama is offline, the overlay displays a recoverable error message:
    `Local model 'qwen2.5:1.5b' is not ready in Ollama. Run 'ollama serve' and 'ollama pull qwen2.5:1.5b'.`

**How to recover:**
1. Check if Ollama is running:
   ```bash
   ollama list
   ```
   *(If it says `could not connect to ollama app`, start it in a terminal with `ollama serve`.)*
2. Pull the required local model configured in `.env` (`qwen2.5:1.5b` by default):
   ```bash
   ollama pull qwen2.5:1.5b
   ```
3. Verify the backend now sees the model as ready (`"llm_ready": true`):
   ```bash
   curl -s http://127.0.0.1:8765/health
   ```
   *(You do **not** need to restart the FastAPI backend or reload Chrome—your very next spoken question in Google Meet will immediately use the local Ollama model!)*

---

### Scenario C — Queue Overflow or Unwanted Long Answer During a Fast Discussion

**What you see:**
- If more than 5 questions are waiting in the FIFO queue while 1 is actively generating, the overlay shows a recoverable overflow warning (`Queue full (max 5 waiting questions)`).
- Or if someone asks a question you don't want answered right now:

**How to recover:**
- Click **`Clear queue`** on the Google Meet overlay to drop all waiting questions while finishing the current one.
- Click **`Pause`** on the overlay to temporarily pause audio processing (`Resume` continues listening).
- Click **`Stop`** on the overlay to immediately cancel an in-progress generation and clear the entire session queue (`0` leaked answers).
