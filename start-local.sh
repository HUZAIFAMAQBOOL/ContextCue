#!/usr/bin/env bash
# Phase 5 (Step 5.4) One-Command Local Launcher for Ubuntu Linux / macOS.
# Usage:
#   ./start-local.sh              # Verifies .env, Ollama, extension/dist, venv, and starts backend on 127.0.0.1:8765
#   ./start-local.sh --check-only # Runs all pre-flight readiness checks and exits 0 without blocking on uvicorn

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -f "${SCRIPT_DIR}/backend/app/main.py" ]]; then
  REPO_ROOT="${SCRIPT_DIR}"
else
  REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
fi
cd "${REPO_ROOT}"

CHECK_ONLY=false
if [[ "${1:-}" == "--check-only" ]]; then
  CHECK_ONLY=true
fi

echo "================================================================"
echo " ContextCue (Local Meeting Assistant) — Local Launcher"
echo " Repo Root: ${REPO_ROOT}"
echo "================================================================"

# 1. Ensure .env exists
if [[ ! -f "${REPO_ROOT}/.env" ]]; then
  cp "${REPO_ROOT}/.env.example" "${REPO_ROOT}/.env"
  echo "[1/4] Created .env from .env.example"
else
  echo "[1/4] Found .env configuration"
fi

OLLAMA_MODEL="$(grep -E '^OLLAMA_MODEL=' "${REPO_ROOT}/.env" | cut -d'=' -f2- | tr -d '[:space:]' || true)"
OLLAMA_MODEL="${OLLAMA_MODEL:-qwen2.5:1.5b}"
BIND_HOST="$(grep -E '^BIND_HOST=' "${REPO_ROOT}/.env" | cut -d'=' -f2- | tr -d '[:space:]' || true)"
BIND_HOST="${BIND_HOST:-127.0.0.1}"
BIND_PORT="$(grep -E '^BIND_PORT=' "${REPO_ROOT}/.env" | cut -d'=' -f2- | tr -d '[:space:]' || true)"
BIND_PORT="${BIND_PORT:-8765}"

# 2. Check Ollama service & model
echo "[2/4] Checking local Ollama service (model: ${OLLAMA_MODEL})..."
if curl -fsS "http://127.0.0.1:11434/api/tags" >/dev/null 2>&1; then
  if ollama list 2>/dev/null | awk '{print $1}' | grep -Fxq "${OLLAMA_MODEL}"; then
    echo "      Ollama is running and model '${OLLAMA_MODEL}' is ready."
  else
    echo "      Pulling '${OLLAMA_MODEL}' via ollama pull..."
    ollama pull "${OLLAMA_MODEL}"
  fi
else
  echo "      WARNING: Ollama is not reachable at http://127.0.0.1:11434. Run 'ollama serve' and 'ollama pull ${OLLAMA_MODEL}'."
fi

# 3. Ensure Chrome extension is built in extension/dist
if [[ ! -f "${REPO_ROOT}/extension/dist/manifest.json" ]]; then
  echo "[3/4] Building Chrome extension into extension/dist..."
  export NVM_DIR="${HOME}/.nvm"
  # shellcheck disable=SC1091
  [[ -s "${NVM_DIR}/nvm.sh" ]] && . "${NVM_DIR}/nvm.sh"
  (
    cd "${REPO_ROOT}/extension"
    [[ -d node_modules ]] || npm install
    npm run build
  )
  echo "      Chrome extension built at extension/dist"
else
  echo "[3/4] Chrome extension build found at extension/dist"
fi

# 4. Locate Python 3.12 virtual environment
if [[ -x "${HOME}/venvs/meeting-assistant/bin/python" ]]; then
  PYTHON_BIN="${HOME}/venvs/meeting-assistant/bin/python"
elif [[ -x "${REPO_ROOT}/.venv/bin/python" ]]; then
  PYTHON_BIN="${REPO_ROOT}/.venv/bin/python"
else
  echo "      Creating Python 3.12 virtual environment at ${HOME}/venvs/meeting-assistant..."
  uv venv "${HOME}/venvs/meeting-assistant" --python 3.12
  uv pip install --python "${HOME}/venvs/meeting-assistant/bin/python" -r "${REPO_ROOT}/backend/requirements.txt"
  PYTHON_BIN="${HOME}/venvs/meeting-assistant/bin/python"
fi
echo "      Using Python environment: ${PYTHON_BIN}"

if [[ "${CHECK_ONLY}" == "true" ]]; then
  echo "[4/4] Pre-flight check complete (--check-only)."
  exit 0
fi

echo "[4/4] Starting FastAPI companion backend on http://${BIND_HOST}:${BIND_PORT} ..."
export PYTHONPATH="${REPO_ROOT}"
exec "${PYTHON_BIN}" -m uvicorn backend.app.main:app --host "${BIND_HOST}" --port "${BIND_PORT}"
