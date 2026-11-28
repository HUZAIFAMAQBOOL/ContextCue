interface AssistantStateResponse {
  isRunning: boolean;
  statusText: string;
  policy?: string;
  errorText?: string;
}

interface HealthResponse {
  protocol_version: string;
  status: string;
  provider_mode: string;
  stt_ready: boolean;
  llm_ready: boolean;
  index_ready: boolean;
  document_count?: number;
  selected_document_count?: number;
  token_valid?: boolean;
}

interface StoredDocumentItem {
  doc_id: string;
  filename: string;
  file_type: string;
  size_bytes: number;
  page_count: number;
  unreadable_pages: number[];
  version: number;
  status: string;
  selected: boolean;
}

interface ListDocumentsResponse {
  protocol_version: string;
  collection_version: number;
  index_ready: boolean;
  documents: StoredDocumentItem[];
}

const BACKEND_URL = "http://127.0.0.1:8765";

const startBtn = document.getElementById("start-btn") as HTMLButtonElement;
const stopBtn = document.getElementById("stop-btn") as HTMLButtonElement;
const statusTextEl = document.getElementById("status-text") as HTMLElement;
const statusDotEl = document.getElementById("status-dot") as HTMLElement;
const hintTextEl = document.getElementById("hint-text") as HTMLElement;

const backendDotEl = document.getElementById("backend-dot") as HTMLElement;
const backendTextEl = document.getElementById("backend-text") as HTMLElement;
const checkBtn = document.getElementById("check-btn") as HTMLButtonElement;
const tokenInput = document.getElementById("token-input") as HTMLInputElement;
const saveTokenBtn = document.getElementById("save-token-btn") as HTMLButtonElement;
const offlineInstructionsEl = document.getElementById("offline-instructions") as HTMLElement;
const askInput = document.getElementById("ask-input") as HTMLInputElement;
const askBtn = document.getElementById("ask-btn") as HTMLButtonElement;
const askResultEl = document.getElementById("ask-result") as HTMLElement;
const policySelect = document.getElementById("policy-select") as HTMLSelectElement;

const docFileInput = document.getElementById("doc-file-input") as HTMLInputElement;
const docUploadBtn = document.getElementById("doc-upload-btn") as HTMLButtonElement;
const docOpenWindowBtn = document.getElementById("doc-open-window-btn") as HTMLButtonElement;
const docDropzoneEl = document.getElementById("doc-dropzone") as HTMLElement;
const docStatusMsgEl = document.getElementById("doc-status-msg") as HTMLElement;
const docListEl = document.getElementById("doc-list") as HTMLElement;
const docSummaryEl = document.getElementById("doc-summary") as HTMLElement;

let backendReady = false;
let currentAssistantRunning = false;

function setDocStatusMessage(text: string, kind: "none" | "info" | "error"): void {
  if (!text || kind === "none") {
    docStatusMsgEl.className = "doc-status-box";
    docStatusMsgEl.textContent = "";
    return;
  }
  docStatusMsgEl.className = `doc-status-box ${kind}`;
  docStatusMsgEl.textContent = text;
}

function renderDocumentList(docs: StoredDocumentItem[]): void {
  const selectedCount = docs.filter((d) => d.selected).length;
  docSummaryEl.textContent = `${selectedCount} / ${docs.length} selected`;
  docListEl.innerHTML = "";

  if (docs.length === 0) {
    const emptyEl = document.createElement("div");
    emptyEl.style.fontSize = "11px";
    emptyEl.style.color = "#64748b";
    emptyEl.textContent = "No documents uploaded yet.";
    docListEl.appendChild(emptyEl);
    return;
  }

  for (const doc of docs) {
    const row = document.createElement("div");
    row.className = "doc-item";

    const left = document.createElement("div");
    left.className = "doc-left";

    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.checked = doc.selected;
    checkbox.title = "Include this document in meeting answers";
    checkbox.addEventListener("change", () => {
      void toggleDocumentSelection(doc.doc_id, checkbox.checked);
    });

    const textCol = document.createElement("div");
    textCol.style.minWidth = "0";
    textCol.style.flex = "1";

    const nameEl = document.createElement("div");
    nameEl.className = "doc-name";
    nameEl.title = doc.filename;
    nameEl.textContent = doc.filename;

    const metaEl = document.createElement("div");
    metaEl.className = "doc-meta";
    const pagesLabel = doc.page_count === 1 ? "1 page" : `${doc.page_count} pages`;
    const warnText =
      doc.unreadable_pages && doc.unreadable_pages.length > 0
        ? ` (${doc.unreadable_pages.length} blank/scanned skipped)`
        : "";
    metaEl.textContent = `${pagesLabel} • v${doc.version}${warnText}`;

    textCol.appendChild(nameEl);
    textCol.appendChild(metaEl);

    left.appendChild(checkbox);
    left.appendChild(textCol);

    const badge = document.createElement("span");
    badge.className = "doc-badge";
    badge.textContent = doc.status === "ready" ? "Ready" : doc.status;

    const delBtn = document.createElement("button");
    delBtn.type = "button";
    delBtn.className = "doc-delete-btn";
    delBtn.textContent = "Delete";
    delBtn.addEventListener("click", () => {
      void removeDocument(doc.doc_id, doc.filename);
    });

    row.appendChild(left);
    row.appendChild(badge);
    row.appendChild(delBtn);
    docListEl.appendChild(row);
  }
}

async function refreshDocuments(): Promise<void> {
  if (!backendReady) {
    renderDocumentList([]);
    return;
  }
  const token = tokenInput.value.trim() || (await getSavedToken());
  try {
    const res = await fetch(`${BACKEND_URL}/documents`, {
      method: "GET",
      headers: token ? { "X-Session-Token": token } : {},
    });
    if (!res.ok) return;
    const data = (await res.json()) as ListDocumentsResponse;
    renderDocumentList(data.documents || []);
  } catch {
    // Ignore transient network errors during poll
  }
}

async function toggleDocumentSelection(docId: string, selected: boolean): Promise<void> {
  const token = tokenInput.value.trim() || (await getSavedToken());
  try {
    const res = await fetch(`${BACKEND_URL}/documents/${encodeURIComponent(docId)}`, {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
        ...(token ? { "X-Session-Token": token } : {}),
      },
      body: JSON.stringify({ selected }),
    });
    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      setDocStatusMessage(`Selection error: ${errData.detail || res.statusText}`, "error");
    } else {
      setDocStatusMessage("", "none");
    }
  } catch (err) {
    setDocStatusMessage(`Selection failed: ${err instanceof Error ? err.message : String(err)}`, "error");
  }
  await refreshDocuments();
}

async function removeDocument(docId: string, filename: string): Promise<void> {
  const token = tokenInput.value.trim() || (await getSavedToken());
  setDocStatusMessage(`Deleting '${filename}'...`, "info");
  try {
    const res = await fetch(`${BACKEND_URL}/documents/${encodeURIComponent(docId)}`, {
      method: "DELETE",
      headers: token ? { "X-Session-Token": token } : {},
    });
    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      setDocStatusMessage(`Delete error: ${errData.detail || res.statusText}`, "error");
    } else {
      setDocStatusMessage(`Deleted '${filename}'.`, "info");
    }
  } catch (err) {
    setDocStatusMessage(`Delete failed: ${err instanceof Error ? err.message : String(err)}`, "error");
  }
  await refreshDocuments();
}

function updateButtons(): void {
  if (currentAssistantRunning) {
    startBtn.disabled = true;
    stopBtn.disabled = false;
  } else {
    startBtn.disabled = !backendReady;
    stopBtn.disabled = true;
  }
}

function renderState(isRunning: boolean, statusText: string, errorText?: string): void {
  currentAssistantRunning = isRunning;
  statusTextEl.textContent = statusText;
  if (isRunning) {
    statusDotEl.className = "status-dot active";
    hintTextEl.textContent =
      "Tab audio capture is active (offscreen document). You can close this popup and still hear the Meet call.";
  } else if (errorText) {
    statusDotEl.className = "status-dot error";
    hintTextEl.textContent = `Capture issue: ${errorText}`;
  } else {
    statusDotEl.className = "status-dot";
    hintTextEl.textContent = backendReady
      ? "Focus your Google Meet tab and click Start to begin tab audio capture."
      : "Connect to the local backend service and save your session token to enable Start.";
  }
  updateButtons();
}

async function getSavedToken(): Promise<string> {
  const data = await chrome.storage.local.get(["sessionToken"]);
  return typeof data.sessionToken === "string" ? data.sessionToken : "";
}

async function checkBackendConnection(): Promise<void> {
  backendTextEl.textContent = "Checking...";
  backendDotEl.className = "status-dot";

  const token = tokenInput.value.trim() || (await getSavedToken());
  if (token && !tokenInput.value) {
    tokenInput.value = token;
  }

  try {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 8000);
    const res = await fetch(`${BACKEND_URL}/health`, {
      method: "GET",
      headers: token ? { "X-Session-Token": token } : {},
      signal: controller.signal,
    });
    clearTimeout(timeout);

    if (!res.ok) {
      throw new Error(`HTTP ${res.status}`);
    }

    const data = (await res.json()) as HealthResponse;
    offlineInstructionsEl.style.display = "none";

    if (data.token_valid) {
      backendReady = true;
      backendDotEl.className = "status-dot active";
      backendTextEl.textContent = "Connected (Token Verified)";
      await refreshDocuments();
    } else {
      backendReady = false;
      backendDotEl.className = "status-dot warn";
      backendTextEl.textContent = token
        ? "Connected (Invalid Token)"
        : "Connected (Enter Session Token)";
    }
  } catch {
    backendReady = false;
    backendDotEl.className = "status-dot error";
    backendTextEl.textContent = "Not running (127.0.0.1:8765)";
    offlineInstructionsEl.style.display = "block";
  }

  renderState(currentAssistantRunning, statusTextEl.textContent || "Idle (Ready)");
}

async function syncState(): Promise<void> {
  const savedToken = await getSavedToken();
  if (savedToken) {
    tokenInput.value = savedToken;
  } else {
    // Pre-fill default local dev token so first test is smooth
    tokenInput.value = "local-dev-token-8765";
    await chrome.storage.local.set({ sessionToken: "local-dev-token-8765" });
  }

  const savedData = await chrome.storage.local.get(["answerPolicy"]);
  if (typeof savedData.answerPolicy === "string" && savedData.answerPolicy) {
    policySelect.value = savedData.answerPolicy;
  }

  await checkBackendConnection();

  try {
    const response = (await chrome.runtime.sendMessage({
      type: "GET_ASSISTANT_STATE",
    })) as AssistantStateResponse | undefined;
    if (response) {
      if (response.policy) {
        policySelect.value = response.policy;
      }
      renderState(response.isRunning, response.statusText, response.errorText);
    }
  } catch {
    renderState(false, "Idle (Ready)");
  }
}

policySelect.addEventListener("change", async () => {
  const policy = policySelect.value;
  await chrome.storage.local.set({ answerPolicy: policy });
  try {
    await chrome.runtime.sendMessage({
      type: "SET_ANSWER_POLICY",
      policy,
    });
  } catch {
    // Ignore if service worker not active
  }
});

saveTokenBtn.addEventListener("click", async () => {
  const token = tokenInput.value.trim();
  await chrome.storage.local.set({ sessionToken: token });
  await checkBackendConnection();
});

checkBtn.addEventListener("click", async () => {
  await checkBackendConnection();
});

startBtn.addEventListener("click", async () => {
  const policy = policySelect.value || "automatic";
  await chrome.storage.local.set({ answerPolicy: policy });
  const response = (await chrome.runtime.sendMessage({
    type: "SET_ASSISTANT_STATE",
    isRunning: true,
    policy,
  })) as AssistantStateResponse | undefined;
  if (response) {
    renderState(response.isRunning, response.statusText);
  }
});

stopBtn.addEventListener("click", async () => {
  const response = (await chrome.runtime.sendMessage({
    type: "SET_ASSISTANT_STATE",
    isRunning: false,
  })) as AssistantStateResponse | undefined;
  if (response) {
    renderState(response.isRunning, response.statusText, response.errorText);
  }
});

async function uploadSelectedFile(file: File | undefined): Promise<void> {
  if (!file) {
    setDocStatusMessage("Select a .pdf, .docx, or .txt file first.", "error");
    return;
  }

  const token = tokenInput.value.trim() || (await getSavedToken());
  docUploadBtn.disabled = true;
  setDocStatusMessage(`Uploading and parsing '${file.name}'...`, "info");

  try {
    const formData = new FormData();
    formData.append("file", file);

    const res = await fetch(`${BACKEND_URL}/documents`, {
      method: "POST",
      headers: token ? { "X-Session-Token": token } : {},
      body: formData,
    });

    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      setDocStatusMessage(`Upload failed: ${data.detail || res.statusText}`, "error");
    } else {
      const doc = data.document as StoredDocumentItem;
      setDocStatusMessage(`Ready: '${doc.filename}' (${doc.page_count} page(s), v${doc.version}).`, "info");
      docFileInput.value = "";
      await refreshDocuments();
    }
  } catch (err) {
    setDocStatusMessage(`Upload request failed: ${err instanceof Error ? err.message : String(err)}`, "error");
  } finally {
    docUploadBtn.disabled = false;
  }
}

// Auto-upload immediately when a file is chosen in the picker
docFileInput.addEventListener("change", () => {
  const file = docFileInput.files?.[0];
  if (file) {
    void uploadSelectedFile(file);
  }
});

// Also support clicking the Upload button or dragging & dropping a file
docUploadBtn.addEventListener("click", () => {
  const file = docFileInput.files?.[0];
  if (!file && !window.location.search.includes("window=1")) {
    // On Linux Chrome, opening a native file dialog inside an extension popup closes the popup.
    // Open this popup in a standalone window so the file dialog never closes it.
    const url = chrome.runtime.getURL("src/popup/index.html?window=1");
    void chrome.tabs.create({ url });
    return;
  }
  void uploadSelectedFile(file);
});

docOpenWindowBtn.addEventListener("click", () => {
  if (window.location.search.includes("window=1")) {
    docFileInput.click();
    return;
  }
  const url = chrome.runtime.getURL("src/popup/index.html?window=1");
  void chrome.tabs.create({ url });
});

docDropzoneEl.addEventListener("dragover", (e) => {
  e.preventDefault();
  docDropzoneEl.style.borderColor = "#38bdf8";
});

docDropzoneEl.addEventListener("dragleave", () => {
  docDropzoneEl.style.borderColor = "#475569";
});

docDropzoneEl.addEventListener("drop", (e) => {
  e.preventDefault();
  docDropzoneEl.style.borderColor = "#475569";
  const file = e.dataTransfer?.files?.[0];
  if (file) {
    void uploadSelectedFile(file);
  }
});

askBtn.addEventListener("click", async () => {
  const question = askInput.value.trim();
  if (!question) return;
  const token = tokenInput.value.trim() || (await getSavedToken());

  const policy = policySelect.value || "automatic";
  askBtn.disabled = true;
  askResultEl.style.display = "block";
  askResultEl.textContent = `Running (${policy})...`;

  try {
    const res = await fetch(`${BACKEND_URL}/ask`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(token ? { "X-Session-Token": token } : {}),
      },
      body: JSON.stringify({ question, policy }),
    });

    const data = await res.json();
    if (!res.ok) {
      askResultEl.textContent = `Error: ${data.detail || res.statusText}`;
    } else if (data.mode === "clarification") {
      askResultEl.textContent = `[Clarification needed] ${data.text}`;
    } else if (data.mode === "abstain") {
      askResultEl.textContent = `[Abstained — ${data.policy || policy}] ${data.text}`;
    } else if (
      (data.mode === "source_excerpt" || data.mode === "document_answer") &&
      Array.isArray(data.sources) &&
      data.sources.length > 0
    ) {
      const src = data.sources[0];
      const tag = data.mode === "source_excerpt" ? "Source excerpt" : "Document answer";
      askResultEl.innerHTML = "";
      const ansDiv = document.createElement("div");
      ansDiv.textContent = `[${tag} — ${src.filename}, page ${src.page}] ${data.text}`;
      const detailsEl = document.createElement("details");
      detailsEl.style.marginTop = "6px";
      detailsEl.style.fontSize = "11px";
      detailsEl.style.color = "#94a3b8";
      const summaryEl = document.createElement("summary");
      summaryEl.style.cursor = "pointer";
      summaryEl.style.color = "#38bdf8";
      summaryEl.textContent = `Show source (${src.filename} — page ${src.page})`;
      const excerptDiv = document.createElement("div");
      excerptDiv.style.marginTop = "4px";
      excerptDiv.style.padding = "6px 8px";
      excerptDiv.style.background = "rgba(15, 23, 42, 0.85)";
      excerptDiv.style.borderRadius = "6px";
      excerptDiv.style.border = "1px solid rgba(148, 163, 184, 0.25)";
      excerptDiv.style.color = "#cbd5e1";
      excerptDiv.textContent = `"${String(src.excerpt || data.text)}"`;
      detailsEl.appendChild(summaryEl);
      detailsEl.appendChild(excerptDiv);
      askResultEl.appendChild(ansDiv);
      askResultEl.appendChild(detailsEl);
    } else {
      askResultEl.textContent = `[General — ${data.model} on ${String(data.placement || "cpu").toUpperCase()} — ${data.generation_ms} ms] ${data.text}`;
    }
  } catch (err) {
    askResultEl.textContent = `Request failed: ${err instanceof Error ? err.message : String(err)}`;
  } finally {
    askBtn.disabled = false;
  }
});

void syncState();
