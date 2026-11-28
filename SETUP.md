# SETUP.md — AI-Assisted & Manual Teammate Setup Guide (Windows 11 & Ubuntu Linux)

> **For Teammates Using an AI Coding Assistant (Cursor / Antigravity / Windsurf / Copilot / Claude Code):**
> Copy and paste this prompt to your AI assistant right after cloning the repository:
> ```text
> Read SETUP.md in the root of this repository and set up the entire Local Meeting Assistant project on my machine step by step. Detect my OS (Windows 11 or Ubuntu Linux) and whether I have an NVIDIA GPU (`nvidia-smi`), create the Python 3.11/3.12 virtual environment, install `backend/requirements.txt`, pull the Ollama model (`qwen2.5:1.5b` for CPU or `qwen3:4b` for RTX GPU), copy `.env.example` to `.env`, build the Chrome extension in `extension/`, run the pytest verification suite, and start the backend on `127.0.0.1:8765`.
> ```

---

## 1. Project Overview

**Local Meeting Assistant** consists of two local components that talk over `127.0.0.1:8765`:
1. **`backend/` (Python 3.11 or 3.12 + FastAPI + Uvicorn):**
   - Captures 16 kHz mono PCM audio frames over WebSocket (`WS /sessions/{id}/stream`).
   - Runs Voice Activity Detection (`SpeechBufferVAD`) and local CPU Speech-to-Text (`faster-whisper base.en`, `int8`).
   - Detects questions/requests (`QuestionDetector`), queues them in FIFO order (`QuestionQueue`), and routes them across `automatic`, `document_only`, and `general_only` policies.
   - Parses and indexes uploaded `.pdf`, `.docx`, and `.txt` documents locally using **SQLite FTS5 BM25 keyword search** + **ONNX CPU `all-MiniLM-L6-v2` semantic embeddings** + **Reciprocal Rank Fusion (RRF)**.
   - Generates grounded answers locally via **Ollama** (`http://127.0.0.1:11434`).
2. **`extension/` (Chrome Manifest V3 Extension — TypeScript + Vite):**
   - Captures Google Meet tab audio (`chrome.tabCapture` + Offscreen `AudioWorklet` 16 kHz downsampler) while keeping speaker passthrough active so you still hear the call.
   - Renders a translucent floating Shadow DOM overlay inside Google Meet with live transcription, detected questions, grounded answers, collapsible source file/page excerpts, policy switching (`Auto` / `Doc-only` / `Gen-only`), and `Pause` / `Stop` / `Dismiss` / `Clear queue` controls.

---

## 2. Prerequisites (What Must Be Installed)

| Tool | Required Version | Check Command | Install Command (Windows 11 PowerShell) | Install Command (Ubuntu Linux) |
|---|---|---|---|---|
| **Git** | 2.x+ | `git --version` | `winget install Git.Git` | `sudo apt update && sudo apt install -y git` |
| **Python** | **3.11 or 3.12** *(Do NOT use Python 3.14 — `onnxruntime` / `ctranslate2` wheels require 3.11 or 3.12)* | `python --version` or `uv python list` | `winget install Python.Python.3.12` | Install `uv`: `curl -LsSf https://astral.sh/uv/install.sh \| sh` then `uv python install 3.12` |
| **Node.js & npm** | **20 LTS or 22 LTS** | `node -v && npm -v` | `winget install OpenJS.NodeJS.LTS` | `curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.1/install.sh \| bash && nvm install 22` |
| **Ollama** | Latest | `ollama --version` | `winget install Ollama.Ollama` (or download from https://ollama.com) | `curl -fsSL https://ollama.com/install.sh \| sh` |
| **Google Chrome** | Desktop Chrome | — | Installed | Installed |

---

## 3. Step-by-Step Setup Instructions (For AI Agent or Human)

### Step A — Create `.env` Configuration

From the repository root folder:

- **Windows 11 (PowerShell):**
  ```powershell
  Copy-Item .env.example .env
  ```
- **Ubuntu / Linux / macOS (Bash):**
  ```bash
  cp .env.example .env
  ```

**Check GPU vs CPU for `.env`:**
Run `nvidia-smi` to check if the machine has an NVIDIA RTX GPU (e.g., HP Victus RTX 3060 6 GB):
- **If CPU-only laptop:** Keep `OLLAMA_MODEL=qwen2.5:1.5b` and `OLLAMA_NUM_CTX=1024` in `.env`.
- **If NVIDIA RTX GPU (6 GB+ VRAM) laptop:** You can either keep `OLLAMA_MODEL=qwen2.5:1.5b` (ultra-fast) or set `OLLAMA_MODEL=qwen3:4b` and `OLLAMA_NUM_CTX=4096` in `.env` (Ollama automatically offloads the LLM to GPU while `faster-whisper` and `onnxruntime` embeddings stay on CPU).

---

### Step B — Pull the Local Ollama Model

Make sure Ollama is running (`ollama serve` if not already running as a service), then pull the model configured in `.env`:

```bash
# Always pull the fast lightweight model first (~986 MB):
ollama pull qwen2.5:1.5b

# Optional: On Windows 11 with NVIDIA RTX 3060 (6 GB VRAM), also pull qwen3:4b (~2.6 GB):
ollama pull qwen3:4b
```

Verify Ollama responds locally:
```bash
ollama list
```

---

### Step C — Create Python 3.12 Virtual Environment & Install Backend Packages

#### Option 1: Windows 11 (PowerShell)
```powershell
# Run from the repository root folder
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r backend/requirements.txt
```
*(If `Activate.ps1` is blocked by Windows ExecutionPolicy, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` first.)*

#### Option 2: Ubuntu Linux (Bash)
> **Important if the repo is on a mounted Windows NTFS drive (`/run/media/...`):** Create the virtual environment in your Linux home folder (`~/venvs/meeting-assistant`) so symlinks and permissions work cleanly.

```bash
# Using uv (recommended) or python3.12 -m venv
uv venv ~/venvs/meeting-assistant --python 3.12
uv pip install --python ~/venvs/meeting-assistant/bin/python -r backend/requirements.txt
```
*(If using standard `python3.12 -m venv` on a native Linux folder: `python3.12 -m venv .venv && source .venv/bin/activate && pip install -r backend/requirements.txt`.)*

---

### Step D — Pre-Download Local Speech & Embedding Models (One-Time Warmup)

Run this one-liner from the project root so `faster-whisper` (`base.en`) and the ONNX embedding model (`sentence-transformers/all-MiniLM-L6-v2`) are cached locally before your first meeting:

- **Windows 11 (PowerShell, with `.venv` active):**
  ```powershell
  $env:PYTHONPATH="."; python -c "from backend.app.audio.stt import stt_engine; from backend.app.retrieval.index import onnx_embedder; stt_engine.ensure_loaded(); onnx_embedder.ensure_loaded(); print('Models cached and ready!')"
  ```
- **Ubuntu Linux (Bash):**
  ```bash
  PYTHONPATH=. ~/venvs/meeting-assistant/bin/python -c "from backend.app.audio.stt import stt_engine; from backend.app.retrieval.index import onnx_embedder; stt_engine.ensure_loaded(); onnx_embedder.ensure_loaded(); print('Models cached and ready!')"
  ```

---

### Step E — Build the Chrome Extension (`extension/dist`)

From the project root:

```bash
cd extension
npm install
npm run build
cd ..
```

This compiles TypeScript and bundles the Chrome extension into **`extension/dist/`**.

---

### Step F — Run the Automated Verification Test Suite

Confirm everything passes on your machine:

- **Windows 11 (PowerShell):**
  ```powershell
  $env:PYTHONPATH="."; pytest backend/tests/test_health.py backend/tests/test_documents_api.py backend/tests/test_retrieval_hybrid.py backend/tests/test_collections_versions.py backend/tests/test_routing_policies.py -q --tb=short
  ```
- **Ubuntu Linux (Bash):**
  ```bash
  PYTHONPATH=. ~/venvs/meeting-assistant/bin/pytest backend/tests/test_health.py backend/tests/test_documents_api.py backend/tests/test_retrieval_hybrid.py backend/tests/test_collections_versions.py backend/tests/test_routing_policies.py -q --tb=short
  ```

---

### Step G — Start the Local Backend Companion Service (One-Command Launcher or Manual)

You can use the **Phase 5 one-command launcher script** from the repository root (which automatically checks `.env`, verifies Ollama + `qwen2.5:1.5b`, builds `extension/dist` if missing, activates your Python 3.12 virtual environment, and starts the FastAPI backend on `127.0.0.1:8765`):

- **Windows 11 (PowerShell — One-Command Launcher):**
  ```powershell
  .\start-local.ps1
  ```
- **Ubuntu Linux (Bash — One-Command Launcher):**
  ```bash
  ./start-local.sh
  ```

*(Or start `uvicorn` manually if you prefer:)*
- **Windows 11 (PowerShell):**
  ```powershell
  $env:PYTHONPATH="."; python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8765
  ```
- **Ubuntu Linux (Bash):**
  ```bash
  PYTHONPATH=. ~/venvs/meeting-assistant/bin/uvicorn backend.app.main:app --host 127.0.0.1 --port 8765
  ```

When it starts, you will see:
```text
================================================================
 Local Meeting Assistant — Backend Service Ready
 Listening on: http://127.0.0.1:8765
 STT Model: base.en (cpu/int8)
 SESSION_TOKEN: local-dev-token-8765
================================================================
```

---

### Step H — Load the Unpacked Extension in Google Chrome

1. Open Google Chrome and go to **`chrome://extensions/`**.
2. Turn ON **Developer mode** (toggle in the top-right corner).
3. Click **Load unpacked** (top-left button).
4. Select the **`extension/dist`** folder inside this repository (**important:** select `extension/dist`, not `extension/`).
5. Pin **Local Meeting Assistant** to your Chrome toolbar and click its icon:
   - Verify the status says **Connected (Token Verified)** (the default token `local-dev-token-8765` is pre-filled).
   - Upload a `.pdf`, `.docx`, or `.txt` file (or use `demo-data/winter_event_plan.pdf` and `demo-data/spring_hackathon_plan.txt`).
   - Open a Google Meet call (`https://meet.google.com/...`), click **Start** in the extension popup, and ask a question out loud!

---

## 4. Troubleshooting Common Issues

- **`ModuleNotFoundError: No module named 'backend'`:**
  Always run `uvicorn` or `pytest` from the **root** folder of the repository with `PYTHONPATH=.` set.
- **Linux Chrome closes the extension popup when choosing a file:**
  Click the blue **`+ Add File`** button in the popup (or **`+ Upload Doc`** directly on the Google Meet overlay) to open a persistent uploader tab that never closes when the system file dialog opens.
- **`Local model 'qwen2.5:1.5b' is not ready in Ollama`:**
  Make sure Ollama is running (`ollama serve`) and run `ollama pull qwen2.5:1.5b`.
- **Model download hangs on first start (faster-whisper `model.bin` stuck at 0 bytes as `*.incomplete` in `~/.cache/huggingface/hub`):**
  Delete the `.incomplete` files and the matching entry in `.locks`, then run the Step D warmup again with `HF_HUB_DISABLE_XET=1` (PowerShell: `$env:HF_HUB_DISABLE_XET="1"`; bash: prefix the command with `HF_HUB_DISABLE_XET=1`).
