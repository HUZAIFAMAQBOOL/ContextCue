const HOST_ID = "local-meeting-assistant-overlay-host";

function initOverlay(): void {
  if (document.getElementById(HOST_ID)) {
    return;
  }

  const host = document.createElement("div");
  host.id = HOST_ID;
  host.style.position = "fixed";
  host.style.bottom = "84px";
  host.style.right = "20px";
  host.style.zIndex = "2147483647";
  document.body.appendChild(host);

  const shadow = host.attachShadow({ mode: "open" });

  const wrapper = document.createElement("div");
  wrapper.innerHTML = `
    <style>
      .card {
        width: 350px;
        background: rgba(15, 23, 42, 0.78);
        backdrop-filter: blur(16px) saturate(180%);
        -webkit-backdrop-filter: blur(16px) saturate(180%);
        color: #f8fafc;
        border: 1px solid rgba(148, 163, 184, 0.25);
        border-radius: 18px;
        box-shadow: 0 16px 38px rgba(2, 6, 23, 0.55), inset 0 1px 0 rgba(255, 255, 255, 0.1);
        font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        padding: 14px 16px;
        font-size: 13px;
        line-height: 1.48;
        transition: transform 0.2s cubic-bezier(0.16, 1, 0.3, 1), box-shadow 0.2s ease, border-color 0.2s ease;
      }
      .card:hover {
        border-color: rgba(56, 189, 248, 0.4);
        box-shadow: 0 20px 44px rgba(2, 6, 23, 0.65), inset 0 1px 0 rgba(255, 255, 255, 0.14);
      }
      .top-bar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 10px;
      }
      .brand {
        font-weight: 700;
        font-size: 13.5px;
        letter-spacing: -0.01em;
        color: #f1f5f9;
      }
      .badges {
        display: flex;
        gap: 6px;
        align-items: center;
      }
      .pill {
        font-size: 11px;
        font-weight: 600;
        padding: 3px 9px;
        border-radius: 999px;
        border: 1px solid rgba(148, 163, 184, 0.3);
        background: rgba(30, 41, 59, 0.72);
        color: #cbd5e1;
        transition: all 0.2s ease;
      }
      .pill.active {
        background: rgba(34, 197, 94, 0.2);
        color: #4ade80;
        border-color: rgba(34, 197, 94, 0.5);
        box-shadow: 0 0 10px rgba(34, 197, 94, 0.2);
      }
      .pill.busy {
        background: rgba(234, 179, 8, 0.2);
        color: #fde047;
        border-color: rgba(234, 179, 8, 0.5);
        box-shadow: 0 0 10px rgba(234, 179, 8, 0.2);
      }
      .pill.paused {
        background: rgba(148, 163, 184, 0.22);
        color: #cbd5e1;
        border-color: rgba(148, 163, 184, 0.45);
      }
      .pill.error {
        background: rgba(239, 68, 68, 0.22);
        color: #fca5a5;
        border-color: rgba(239, 68, 68, 0.5);
      }
      .pill.mode {
        color: #38bdf8;
        border-color: rgba(2, 132, 199, 0.55);
        background: rgba(2, 132, 199, 0.15);
      }
      .upload-pill-btn {
        background: rgba(30, 41, 59, 0.78);
        color: #38bdf8;
        border: 1px solid rgba(56, 189, 248, 0.45);
        border-radius: 999px;
        padding: 3px 9px;
        font-size: 11px;
        font-weight: 600;
        cursor: pointer;
        transition: all 0.18s cubic-bezier(0.16, 1, 0.3, 1);
      }
      .upload-pill-btn:hover {
        background: rgba(56, 189, 248, 0.22);
        border-color: #38bdf8;
        color: #e0f2fe;
        transform: translateY(-1px) scale(1.02);
        box-shadow: 0 4px 12px rgba(56, 189, 248, 0.25);
      }
      .upload-pill-btn:active {
        transform: translateY(0) scale(0.98);
      }
      .section-label {
        font-size: 10.5px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #94a3b8;
        margin-top: 8px;
        margin-bottom: 3px;
      }
      .live-speech-box {
        font-size: 12px;
        color: #cbd5e1;
        background: rgba(15, 23, 42, 0.6);
        border: 1px solid rgba(148, 163, 184, 0.2);
        border-radius: 10px;
        padding: 6px 10px;
        margin-bottom: 6px;
        font-style: italic;
        transition: border-color 0.2s ease;
      }
      .question-box {
        font-weight: 600;
        color: #f8fafc;
        margin-bottom: 6px;
        padding: 2px 0;
      }
      .answer-box {
        background: rgba(30, 41, 59, 0.68);
        border: 1px solid rgba(148, 163, 184, 0.24);
        border-radius: 12px;
        padding: 10px 12px;
        color: #f1f5f9;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.05);
        transition: all 0.2s ease;
      }
      details {
        margin-top: 8px;
        font-size: 12px;
        color: #94a3b8;
      }
      summary {
        cursor: pointer;
        color: #38bdf8;
        font-weight: 500;
        padding: 2px 4px;
        border-radius: 6px;
        transition: color 0.15s ease, background 0.15s ease;
      }
      summary:hover {
        color: #7dd3fc;
        background: rgba(56, 189, 248, 0.1);
      }
      .source-excerpt {
        margin-top: 5px;
        padding: 8px 10px;
        background: rgba(15, 23, 42, 0.65);
        border-radius: 10px;
        border: 1px solid rgba(148, 163, 184, 0.22);
        color: #cbd5e1;
        white-space: pre-wrap;
        max-height: 150px;
        overflow-y: auto;
      }
      .controls {
        display: flex;
        gap: 7px;
        margin-top: 12px;
      }
      .btn {
        flex: 1;
        background: rgba(30, 41, 59, 0.78);
        color: #e2e8f0;
        border: 1px solid rgba(148, 163, 184, 0.3);
        border-radius: 10px;
        padding: 6px 8px;
        font-size: 11.5px;
        font-weight: 600;
        cursor: pointer;
        transition: all 0.18s cubic-bezier(0.16, 1, 0.3, 1);
      }
      .btn:hover {
        background: rgba(51, 65, 85, 0.9);
        border-color: rgba(148, 163, 184, 0.55);
        color: #ffffff;
        transform: translateY(-1.5px);
        box-shadow: 0 5px 12px rgba(0, 0, 0, 0.28);
      }
      .btn:active {
        transform: translateY(0) scale(0.97);
      }
      .btn.stop {
        border-color: rgba(239, 68, 68, 0.5);
        background: rgba(127, 29, 29, 0.35);
        color: #fca5a5;
      }
      .btn.stop:hover {
        background: rgba(220, 38, 38, 0.45);
        border-color: #ef4444;
        color: #fef2f2;
        box-shadow: 0 5px 14px rgba(220, 38, 38, 0.3);
      }
    </style>
    <div class="card" id="overlay-card">
      <div class="top-bar">
        <span class="brand">Local Meeting Assistant</span>
        <div class="badges">
          <button
            id="btn-upload-doc"
            class="upload-pill-btn"
            type="button"
            title="Upload a PDF, DOCX, or TXT meeting document directly from Google Meet"
          >
            + Upload Doc
          </button>
          <input
            id="overlay-file-input"
            type="file"
            accept=".pdf,.docx,.txt,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,text/plain"
            style="display: none;"
          />
          <span class="pill mode">Local</span>
          <button
            id="policy-pill"
            class="upload-pill-btn"
            type="button"
            title="Click to switch answer routing policy (Auto → Doc-only → Gen-only)"
          >
            Policy: Auto
          </button>
          <span class="pill" id="status-pill">Idle (Ready)</span>
        </div>
      </div>
      <div
        id="overlay-doc-banner"
        style="display: none; margin-bottom: 6px; padding: 5px 8px; border-radius: 6px; font-size: 11.5px; background: #0f172a; border: 1px solid #334155; color: #bae6fd;"
      ></div>

      <div class="section-label">Live Heard Speech (<span id="stt-meta">Waiting...</span>)</div>
      <div class="live-speech-box" id="live-speech-text">
        Listening for speech in Google Meet...
      </div>

      <div class="section-label">Detected Question</div>
      <div class="question-box" id="question-text">
        Waiting for a question in Google Meet...
      </div>

      <div class="section-label">Suggested Answer (<span id="answer-type">Placeholder</span>)</div>
      <div class="answer-box" id="answer-text">
        Step 1.1 placeholder panel loaded. Click Start in the extension popup or use the buttons below.
      </div>

      <details id="source-details" style="display: none;">
        <summary id="source-summary">Show source (example_plan.pdf — page 1)</summary>
        <div class="source-excerpt" id="source-excerpt">
          Collapsible source excerpt preview (Step 3.8).
        </div>
      </details>

      <div class="controls">
        <button class="btn" id="btn-pause" type="button">Pause</button>
        <button class="btn stop" id="btn-stop" type="button">Stop</button>
        <button class="btn" id="btn-dismiss" type="button">Dismiss</button>
        <button class="btn" id="btn-clear" type="button">Clear queue</button>
      </div>
    </div>
  `;

  shadow.appendChild(wrapper);

  const statusPill = shadow.getElementById("status-pill") as HTMLElement;
  const policyPill = shadow.getElementById("policy-pill") as HTMLElement;
  const sttMeta = shadow.getElementById("stt-meta") as HTMLElement;
  const liveSpeechText = shadow.getElementById("live-speech-text") as HTMLElement;
  const questionText = shadow.getElementById("question-text") as HTMLElement;
  const answerType = shadow.getElementById("answer-type") as HTMLElement;
  const answerText = shadow.getElementById("answer-text") as HTMLElement;
  const sourceDetails = shadow.getElementById("source-details") as HTMLDetailsElement;
  const sourceSummary = shadow.getElementById("source-summary") as HTMLElement;
  const sourceExcerpt = shadow.getElementById("source-excerpt") as HTMLElement;
  const btnPause = shadow.getElementById("btn-pause") as HTMLButtonElement;
  const btnStop = shadow.getElementById("btn-stop") as HTMLButtonElement;
  const btnDismiss = shadow.getElementById("btn-dismiss") as HTMLButtonElement;
  const btnClear = shadow.getElementById("btn-clear") as HTMLButtonElement;
  const btnUploadDoc = shadow.getElementById("btn-upload-doc") as HTMLButtonElement;
  const overlayFileInput = shadow.getElementById("overlay-file-input") as HTMLInputElement;
  const overlayDocBanner = shadow.getElementById("overlay-doc-banner") as HTMLElement;

  btnUploadDoc.addEventListener("click", () => {
    overlayFileInput.click();
  });

  overlayFileInput.addEventListener("change", async () => {
    const file = overlayFileInput.files?.[0];
    if (!file) return;
    overlayDocBanner.style.display = "block";
    overlayDocBanner.style.color = "#bae6fd";
    overlayDocBanner.textContent = `Uploading '${file.name}'...`;

    try {
      const storage = await chrome.storage.local.get(["sessionToken"]);
      const token =
        typeof storage.sessionToken === "string" && storage.sessionToken.trim()
          ? storage.sessionToken.trim()
          : "local-dev-token-8765";

      const formData = new FormData();
      formData.append("file", file);

      const res = await fetch("http://127.0.0.1:8765/documents", {
        method: "POST",
        headers: { "X-Session-Token": token },
        body: formData,
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        overlayDocBanner.style.color = "#fecaca";
        overlayDocBanner.textContent = `Upload failed: ${data.detail || res.statusText}`;
      } else {
        const doc = data.document;
        overlayDocBanner.style.color = "#4ade80";
        overlayDocBanner.textContent = `Document ready: ${doc.filename} (${doc.page_count} page(s), v${doc.version})`;
      }
    } catch (err) {
      overlayDocBanner.style.color = "#fecaca";
      overlayDocBanner.textContent = `Upload error: ${err instanceof Error ? err.message : String(err)}`;
    } finally {
      overlayFileInput.value = "";
    }
  });

  let currentIsPaused = false;
  let lastRenderedQuestion = "";
  let currentPolicy: "automatic" | "document_only" | "general_only" = "automatic";

  policyPill.addEventListener("click", () => {
    const nextPolicy: "automatic" | "document_only" | "general_only" =
      currentPolicy === "automatic"
        ? "document_only"
        : currentPolicy === "document_only"
        ? "general_only"
        : "automatic";
    currentPolicy = nextPolicy;
    policyPill.textContent =
      nextPolicy === "document_only"
        ? "Policy: Doc-only"
        : nextPolicy === "general_only"
        ? "Policy: Gen-only"
        : "Policy: Auto";
    void chrome.runtime.sendMessage({
      type: "SET_ANSWER_POLICY",
      policy: nextPolicy,
    });
  });

  function applyState(
    isRunning: boolean,
    statusText: string,
    uiState?: string,
    isPaused?: boolean,
    pendingCount?: number,
    errorText?: string,
    lastTranscript?: string,
    lastSttMs?: number,
    lastIsQuestion?: boolean,
    lastQuestionText?: string,
    lastAnswerText?: string,
    lastAnswerLabel?: string,
    lastSourceSummary?: string,
    lastSourceExcerpt?: string,
    policy?: string
  ): void {
    currentIsPaused = Boolean(isPaused);
    if (policy === "document_only" || policy === "general_only" || policy === "automatic") {
      currentPolicy = policy;
    }
    policyPill.textContent =
      currentPolicy === "document_only"
        ? "Policy: Doc-only"
        : currentPolicy === "general_only"
        ? "Policy: Gen-only"
        : "Policy: Auto";
    btnPause.textContent = currentIsPaused ? "Resume" : "Pause";
    btnClear.textContent =
      typeof pendingCount === "number" && pendingCount > 0
        ? `Clear queue (${pendingCount})`
        : "Clear queue";

    statusPill.textContent = statusText;
    statusPill.classList.remove("active", "busy", "paused", "error");

    if (uiState === "error" || (!isRunning && errorText)) {
      statusPill.classList.add("error");
    } else if (isRunning && currentIsPaused) {
      statusPill.classList.add("paused");
    } else if (isRunning && (uiState === "transcribing" || uiState === "queued" || uiState === "answering")) {
      statusPill.classList.add("busy");
    } else if (isRunning) {
      statusPill.classList.add("active");
    }

    if (isRunning) {
      // 1. Always update Live Heard Speech on every utterance
      if (lastTranscript) {
        const tag = lastIsQuestion ? "Question detected" : "Statement ignored";
        sttMeta.textContent = lastSttMs ? `${tag} · ${lastSttMs} ms` : tag;
        liveSpeechText.textContent = `"${lastTranscript}"`;
      } else {
        sttMeta.textContent = currentIsPaused ? "Paused" : "Listening...";
        liveSpeechText.textContent = currentIsPaused
          ? "Audio capture is paused. Click Resume to continue listening."
          : "Listening for speech in Google Meet...";
      }

      // 2. Display error banner or most recent Detected Question & Suggested Answer
      if (errorText && uiState === "error") {
        answerType.textContent = "Error";
        answerText.textContent = errorText;
      } else if (lastQuestionText && lastAnswerText) {
        questionText.textContent = lastQuestionText;
        answerType.textContent = lastAnswerLabel || "General answer";
        answerText.textContent = lastAnswerText;
        if (lastSourceSummary && lastSourceExcerpt) {
          // Step 3.8: Collapsed by default whenever a new question/answer arrives; expands on click
          if (lastQuestionText !== lastRenderedQuestion) {
            sourceDetails.open = false;
            lastRenderedQuestion = lastQuestionText;
          }
          sourceDetails.style.display = "block";
          sourceSummary.textContent = lastSourceSummary;
          sourceExcerpt.textContent = `"${lastSourceExcerpt}"`;
        } else {
          sourceDetails.open = false;
          sourceDetails.style.display = "none";
        }
      } else {
        sourceDetails.open = false;
        sourceDetails.style.display = "none";
        questionText.textContent = "Waiting for a question in Google Meet...";
        answerType.textContent = currentIsPaused ? "Paused" : "Listening";
        answerText.textContent =
          "Ask a question out loud in the call to get an automatic local answer here.";
      }
    } else if (errorText) {
      sttMeta.textContent = "Disconnected";
      liveSpeechText.textContent = "Companion service connection lost.";
      answerType.textContent = "Error";
      answerText.textContent = errorText;
    } else {
      sourceDetails.style.display = "none";
      sttMeta.textContent = "Stopped";
      liveSpeechText.textContent = "Session stopped & context reset.";
      questionText.textContent = "Waiting for a question in Google Meet...";
      answerType.textContent = "Stopped";
      answerText.textContent = "Previous session context cleared. Click Start in the extension popup to begin a fresh session.";
    }
  }

  btnPause.addEventListener("click", () => {
    void chrome.runtime.sendMessage({
      type: "SEND_CONTROL_ACTION",
      action: currentIsPaused ? "resume" : "pause",
    });
  });

  btnStop.addEventListener("click", () => {
    void chrome.runtime.sendMessage({
      type: "SET_ASSISTANT_STATE",
      isRunning: false,
    });
  });

  btnDismiss.addEventListener("click", () => {
    void chrome.runtime.sendMessage({
      type: "DISMISS_CURRENT_ANSWER",
    });
  });

  btnClear.addEventListener("click", () => {
    void chrome.runtime.sendMessage({
      type: "SEND_CONTROL_ACTION",
      action: "clear_queue",
    });
  });

  chrome.runtime.onMessage.addListener((message) => {
    if (message?.type === "OVERLAY_STATE_UPDATE") {
      applyState(
        Boolean(message.isRunning),
        String(message.statusText || "Idle"),
        typeof message.uiState === "string" ? message.uiState : undefined,
        Boolean(message.isPaused),
        typeof message.pendingCount === "number" ? message.pendingCount : undefined,
        typeof message.errorText === "string" ? message.errorText : undefined,
        typeof message.lastTranscript === "string" ? message.lastTranscript : undefined,
        typeof message.lastSttMs === "number" ? message.lastSttMs : undefined,
        typeof message.lastIsQuestion === "boolean" ? message.lastIsQuestion : undefined,
        typeof message.lastQuestionText === "string" ? message.lastQuestionText : undefined,
        typeof message.lastAnswerText === "string" ? message.lastAnswerText : undefined,
        typeof message.lastAnswerLabel === "string" ? message.lastAnswerLabel : undefined,
        typeof message.lastSourceSummary === "string" ? message.lastSourceSummary : undefined,
        typeof message.lastSourceExcerpt === "string" ? message.lastSourceExcerpt : undefined,
        typeof message.policy === "string" ? message.policy : undefined
      );
    }
  });

  void chrome.runtime
    .sendMessage({ type: "GET_ASSISTANT_STATE" })
    .then(
      (
        res:
          | {
              isRunning?: boolean;
              statusText?: string;
              uiState?: string;
              isPaused?: boolean;
              policy?: string;
              pendingCount?: number;
              errorText?: string;
              lastTranscript?: string;
              lastSttMs?: number;
              lastIsQuestion?: boolean;
              lastQuestionText?: string;
              lastAnswerText?: string;
              lastAnswerLabel?: string;
              lastSourceSummary?: string;
              lastSourceExcerpt?: string;
            }
          | undefined
      ) => {
        if (res && typeof res.isRunning === "boolean") {
          applyState(
            res.isRunning,
            res.statusText || "Idle (Ready)",
            res.uiState,
            res.isPaused,
            res.pendingCount,
            res.errorText,
            res.lastTranscript,
            res.lastSttMs,
            res.lastIsQuestion,
            res.lastQuestionText,
            res.lastAnswerText,
            res.lastAnswerLabel,
            res.lastSourceSummary,
            res.lastSourceExcerpt,
            res.policy
          );
        }
      }
    )
    .catch(() => {
      // Service worker not awake yet
    });
}

initOverlay();
