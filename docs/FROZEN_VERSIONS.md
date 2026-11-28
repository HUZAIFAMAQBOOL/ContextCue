# Phase 5 (Step 5.1): Frozen Versions, Model Digests, and Reproducible Setup Checklist

**Frozen on:** 28 November 2026
**Checkpoint:** `checkpoint-5.1`
**Mode:** Core Local MVP (`ANSWER_PROVIDER=local`, `ENABLE_API_MODE=false`)

---

## 1. Local AI Models & Digests

| Component | Model Identifier | Quantization / Format | Digest / Snapshot | Placement |
|---|---|---|---|---|
| **Local LLM Answer Provider** | `qwen2.5:1.5b` (via Ollama `0.40.18`, `http://127.0.0.1:11434`) | `Q4_K_M` (`986 MB`) | Ollama digest: `65ec06548149` (blob `sha256:183715c43589...`) | CPU on Ubuntu dev laptop (`num_ctx=1024`, `temperature=0.0`); GPU on Windows 11 RTX 3060 (`qwen2.5:1.5b` or `qwen3:4b`) |
| **Speech-to-Text (STT)** | `Systran/faster-whisper-base.en` (`STT_MODEL=base.en`) | CTranslate2 `int8` | Hugging Face Hub `Systran/faster-whisper-base.en` | CPU (`cpu_threads=6`, `beam_size=2`, RMS AGC + document vocabulary prompt) |
| **Semantic Embeddings** | `sentence-transformers/all-MiniLM-L6-v2` | ONNX `model.onnx` + `tokenizer.json` (384-dim L2-normalized) | Snapshot `1110a243fdf4706b3f48f1d95db1a4f5529b4d41` | CPU (`onnxruntime` `CPUExecutionProvider`, `intra_op_num_threads=4`) |
| **Keyword Search & Fusion** | SQLite FTS5 (`unicode61` BM25) + Reciprocal Rank Fusion (`k=60`) | Built-in Python `sqlite3` in-memory FTS5 virtual table | Python 3.12 standard library | CPU (in-memory) |

---

## 2. Frozen Runtime & Tooling Versions

| Runtime / Tool | Verified Version | Notes |
|---|---|---|
| **OS (Development / Evaluation Machine)** | Ubuntu 26.04.1 LTS (Linux 7.0.0-43-generic x86_64) | HP EliteBook 840 G8 (Intel Core i5-1145G7 @ 2.60 GHz, 14 GiB RAM) |
| **Python** | `3.12.16` | Virtual environment at `~/venvs/meeting-assistant` (created via `uv 0.13.9`) |
| **Node.js & npm** | Node.js `v22.23.5` / npm `10.9.9` | Managed via `nvm 0.40.1` |
| **Ollama** | `0.40.18` | Local server on `127.0.0.1:11434` |
| **Google Chrome** | `158.0.8127.88` | Manifest V3 unpacked extension loaded from `extension/dist` |
| **Git** | `2.53.0` | Checkpoints tagged `checkpoint-0.4` through `checkpoint-5.1` |

---

## 3. Frozen Python Package Versions (`~/venvs/meeting-assistant`)

Exact `uv pip list --format=freeze` output from the verified Python 3.12.16 environment:

```text
annotated-doc==0.0.7
annotated-types==0.8.0
anyio==4.16.0
av==19.0.2
certifi==2026.11.20
click==8.5.1
ctranslate2==4.9.1
fastapi==0.165.0
faster-whisper==1.2.1
filelock==4.3.1
flatbuffers==25.12.19
fsspec==2026.9.0
h11==0.16.0
hf-xet==1.8.0
httpcore==1.0.9
httpcore2==2.16.2
httptools==0.9.0
httpx==0.28.1
httpx2==2.16.2
huggingface-hub==2.4.0
idna==3.20
iniconfig==2.3.1
numpy==2.5.5
onnxruntime==1.32.0
opentelemetry-api==1.45.2
packaging==26.4
pluggy==1.7.0
protobuf==7.36.2
pydantic==2.14.4
pydantic-core==2.50.5
pygments==2.21.0
pypdf==7.1.1
pytest==9.2.0
python-dotenv==1.2.4
python-multipart==0.0.34
pyyaml==6.0.4
starlette==1.10.0
tokenizers==0.23.3
tqdm==4.70.1
truststore==0.10.5
typing-extensions==4.16.0
typing-inspection==0.4.5
uvicorn==0.54.0
uvloop==0.23.0
watchfiles==1.3.0
websockets==17.4
```

---

## 4. Frozen Chrome Extension Build Dependencies (`extension/package.json`)

```json
{
  "devDependencies": {
    "@types/chrome": "^0.0.287",
    "typescript": "^5.6.3",
    "vite": "^5.4.11"
  }
}
```
*(Resolved lockfile versions in `extension/package-lock.json`: `vite@5.4.21`, `typescript@5.6.3`, `@types/chrome@0.0.287`.)*

---

## 5. Frozen Runtime Settings (`.env.example` / `.env`)

| Setting | Default Frozen Value | Purpose |
|---|---|---|
| `BIND_HOST` | `127.0.0.1` | Loopback-only binding (never `0.0.0.0`) |
| `BIND_PORT` | `8765` | Local FastAPI HTTP + WebSocket port |
| `SESSION_TOKEN` | `local-dev-token-8765` | Shared token verified by `X-Session-Token` header and WebSocket query parameter |
| `STT_MODEL` | `base.en` | `faster-whisper` English model |
| `STT_DEVICE` | `cpu` | Runs STT on CPU so GPU VRAM (if present) stays free for Ollama |
| `STT_COMPUTE_TYPE` | `int8` | 8-bit integer quantization for fast CPU inference |
| `OLLAMA_HOST` | `http://127.0.0.1:11434` | Local Ollama endpoint |
| `OLLAMA_MODEL` | `qwen2.5:1.5b` | Default local LLM (`qwen3:4b` optional on RTX 3060 6 GB) |
| `OLLAMA_NUM_CTX` | `1024` | Context window size (`4096` optional on RTX 3060) |
| `ANSWER_PROVIDER` | `local` | Default local inference mode |
| `ENABLE_API_MODE` | `false` | Optional cloud API mode disabled by default |
| `ENABLE_NAME_FILTER` | `false` | Optional name filter disabled by default (answers all detected questions per D6) |
| `MAX_UPLOAD_MB` | `25` | Maximum upload file size (`25 MB`, returns HTTP 413 if exceeded) |

---

## 6. Known-Working Setup & Verification Checklist

1. **Copy `.env`:** `cp .env.example .env`
2. **Verify Ollama & model:** `ollama list` shows `qwen2.5:1.5b` (`65ec06548149`).
3. **Verify Python venv & warm models:**
   ```bash
   PYTHONPATH=. ~/venvs/meeting-assistant/bin/python -c "from backend.app.audio.stt import stt_engine; from backend.app.retrieval.index import onnx_embedder; stt_engine.ensure_loaded(); onnx_embedder.ensure_loaded(); print('READY')"
   ```
4. **Build Chrome Extension:**
   ```bash
   cd extension && npm install && npm run build && cd ..
   ```
5. **Start Backend Service:**
   ```bash
   PYTHONPATH=. ~/venvs/meeting-assistant/bin/uvicorn backend.app.main:app --host 127.0.0.1 --port 8765
   ```
6. **Load Unpacked Extension in Chrome:** Open `chrome://extensions/`, enable **Developer mode**, click **Load unpacked**, and select `extension/dist`.
