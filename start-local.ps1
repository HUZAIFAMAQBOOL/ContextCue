#Requires -Version 5.1
<#
.SYNOPSIS
    Phase 5 (Step 5.4) One-Command Local Launcher for Windows 11 PowerShell.
.DESCRIPTION
    1. Ensures `.env` exists (copies from `.env.example` if missing).
    2. Checks that Ollama is running locally on `127.0.0.1:11434` and that the configured `OLLAMA_MODEL` is pulled.
    3. Ensures the Chrome MV3 extension is built in `extension/dist` (runs `npm install` & `npm run build` if missing).
    4. Locates the Python 3.11/3.12 virtual environment (`.venv\Scripts\python.exe`) and starts the FastAPI backend on `127.0.0.1:8765`.
    5. Supports `-CheckOnly` for automated pre-flight verification without blocking on the server loop.
#>
param(
    [switch]$CheckOnly
)

$ErrorActionPreference = "Stop"
$RepoRoot = if (Test-Path (Join-Path $PSScriptRoot "backend\app\main.py")) {
    $PSScriptRoot
} else {
    Split-Path -Parent $PSScriptRoot
}
Set-Location $RepoRoot

Write-Host "================================================================" -ForegroundColor Cyan
Write-Host " ContextCue (Local Meeting Assistant) — Windows 11 Launcher" -ForegroundColor Cyan
Write-Host " Repo Root: $RepoRoot" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan

# 1. Ensure .env exists
$EnvFile = Join-Path $RepoRoot ".env"
$EnvExample = Join-Path $RepoRoot ".env.example"
if (-not (Test-Path $EnvFile)) {
    if (Test-Path $EnvExample) {
        Copy-Item $EnvExample $EnvFile
        Write-Host "[1/4] Created .env from .env.example" -ForegroundColor Green
    } else {
        throw "Missing .env and .env.example in $RepoRoot"
    }
} else {
    Write-Host "[1/4] Found .env configuration" -ForegroundColor Green
}

# Read OLLAMA_MODEL and BIND_PORT from .env
$OllamaModel = "qwen2.5:1.5b"
$BindHost = "127.0.0.1"
$BindPort = "8765"
foreach ($line in Get-Content $EnvFile) {
    if ($line -match "^\s*OLLAMA_MODEL\s*=\s*(.+)\s*$") { $OllamaModel = $Matches[1].Trim() }
    if ($line -match "^\s*BIND_HOST\s*=\s*(.+)\s*$") { $BindHost = $Matches[1].Trim() }
    if ($line -match "^\s*BIND_PORT\s*=\s*(.+)\s*$") { $BindPort = $Matches[1].Trim() }
}

# 2. Check Ollama service & model
Write-Host "[2/4] Checking local Ollama service (model: $OllamaModel)..." -ForegroundColor Yellow
try {
    $tags = Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -Method Get -TimeoutSec 3
    $installed = @($tags.models | ForEach-Object { $_.name })
    if ($installed -notcontains $OllamaModel -and $installed -notcontains "$OllamaModel`:latest") {
        Write-Host "      Model '$OllamaModel' not found locally. Pulling via 'ollama pull $OllamaModel'..." -ForegroundColor Yellow
        & ollama pull $OllamaModel
    } else {
        Write-Host "      Ollama is running and model '$OllamaModel' is ready." -ForegroundColor Green
    }
} catch {
    Write-Warning "Ollama is not reachable at http://127.0.0.1:11434. Please start Ollama ('ollama serve') and run 'ollama pull $OllamaModel'."
}

# 3. Ensure Chrome extension is built in extension/dist
$ExtDist = Join-Path $RepoRoot "extension\dist\manifest.json"
if (-not (Test-Path $ExtDist)) {
    Write-Host "[3/4] Building Chrome extension into extension/dist..." -ForegroundColor Yellow
    Push-Location (Join-Path $RepoRoot "extension")
    if (-not (Test-Path "node_modules")) {
        & npm install
    }
    & npm run build
    Pop-Location
    Write-Host "      Chrome extension built at extension\dist" -ForegroundColor Green
} else {
    Write-Host "[3/4] Chrome extension build found at extension\dist" -ForegroundColor Green
}

# 4. Locate Python virtual environment
$VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Host "      Virtual environment .venv not found. Creating Python 3.12 venv..." -ForegroundColor Yellow
    & py -3.12 -m venv (Join-Path $RepoRoot ".venv")
    & $VenvPython -m pip install --upgrade pip
    & $VenvPython -m pip install -r (Join-Path $RepoRoot "backend\requirements.txt")
}

$env:PYTHONPATH = $RepoRoot
if ($CheckOnly) {
    Write-Host "[4/4] Pre-flight check complete (-CheckOnly)." -ForegroundColor Green
    exit 0
}

Write-Host "[4/4] Starting FastAPI companion backend on http://${BindHost}:${BindPort} ..." -ForegroundColor Green
& $VenvPython -m uvicorn backend.app.main:app --host $BindHost --port $BindPort
