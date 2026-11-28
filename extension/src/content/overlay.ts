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
      :host {
        all: initial;
      }
      * {
        box-sizing: border-box;
      }
      .card {
        --accent: #8ee6c4;
        --text: #ecebe8;
        --text-2: #9a9a96;
        --text-3: #6b6b68;
        --danger: #ff8a7a;
        --warn: #f0c27a;
        --hairline: rgba(255, 255, 255, 0.1);
        width: 360px;
        max-width: calc(100vw - 40px);
        interpolate-size: allow-keywords;
        background: rgba(18, 19, 22, 0.62);
        backdrop-filter: blur(20px) saturate(140%);
        -webkit-backdrop-filter: blur(20px) saturate(140%);
        color: var(--text);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 14px;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.07), 0 18px 48px rgba(0, 0, 0, 0.45);
        font-family: "Segoe UI Variable", "Segoe UI", system-ui, -apple-system, sans-serif;
        padding: 12px 14px 14px;
        font-size: 13px;
        line-height: 1.45;
      }
      button {
        font-family: inherit;
        cursor: pointer;
      }
      button:focus-visible,
      summary:focus-visible {
        outline: 2px solid var(--accent);
        outline-offset: 2px;
      }
      .top-bar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 8px;
        cursor: grab;
        user-select: none;
        touch-action: none;
      }
      .top-bar.dragging {
        cursor: grabbing;
      }
      .brand {
        display: inline-flex;
        align-items: center;
        gap: 5px;
        font-weight: 600;
        font-size: 14px;
        letter-spacing: -0.01em;
        color: var(--text);
      }
      .drag-grip {
        color: var(--text-3);
        font-size: 12px;
        letter-spacing: -1px;
      }
      .brand b {
        font-weight: 600;
        color: var(--accent);
      }
      .badges {
        display: flex;
        gap: 6px;
        align-items: center;
        min-width: 0;
      }
      .pill {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        max-width: 150px;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        font-size: 11px;
        font-weight: 500;
        padding: 3px 9px;
        border-radius: 999px;
        border: 1px solid var(--hairline);
        background: rgba(255, 255, 255, 0.06);
        color: var(--text-2);
        transition: background 150ms ease, border-color 150ms ease, color 150ms ease;
      }
      .pill::before {
        content: "";
        flex: 0 0 auto;
        width: 6px;
        height: 6px;
        border-radius: 50%;
        background: var(--text-3);
      }
      .pill.active {
        color: var(--text);
      }
      .pill.active::before {
        background: var(--accent);
        box-shadow: 0 0 0 3px rgba(142, 230, 196, 0.18);
      }
      .pill.busy {
        color: var(--text);
      }
      .pill.busy::before {
        background: var(--warn);
      }
      .pill.paused::before {
        background: var(--text-2);
      }
      .pill.error {
        color: var(--danger);
        border-color: rgba(255, 138, 122, 0.3);
        background: rgba(255, 138, 122, 0.1);
      }
      .pill.error::before {
        background: var(--danger);
      }
      .chip-btn {
        background: rgba(255, 255, 255, 0.06);
        color: var(--text);
        border: 1px solid var(--hairline);
        border-radius: 999px;
        padding: 3px 9px;
        font-size: 11px;
        font-weight: 500;
        white-space: nowrap;
        transition: background 150ms ease, border-color 150ms ease;
      }
      .chip-btn:hover {
        background: rgba(255, 255, 255, 0.11);
        border-color: rgba(255, 255, 255, 0.2);
      }
      .icon-btn {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 24px;
        height: 24px;
        padding: 0;
        color: var(--text-2);
        background: transparent;
        border: 1px solid transparent;
        border-radius: 8px;
        transition: background 150ms ease, color 150ms ease;
      }
      .icon-btn:hover {
        background: rgba(255, 255, 255, 0.08);
        color: var(--text);
      }
      .icon-btn svg {
        width: 14px;
        height: 14px;
        transition: transform 200ms ease;
      }
      .card.min .icon-btn svg {
        transform: rotate(180deg);
      }
      .body {
        display: grid;
        grid-template-rows: 1fr;
        margin-top: 10px;
        transition: grid-template-rows 220ms ease, opacity 180ms ease, margin 220ms ease;
      }
      .body > .body-inner {
        min-height: 0;
        overflow: hidden;
      }
      .card.min {
        width: auto;
        padding: 8px 10px;
        border-radius: 999px;
      }
      .card.min .body {
        grid-template-rows: 0fr;
        opacity: 0;
        margin-top: 0;
        pointer-events: none;
        visibility: hidden;
      }
      .card.min .hide-min {
        display: none;
      }
      .section-label {
        font-size: 10.5px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: var(--text-3);
        margin: 12px 0 4px;
      }
      .question-box {
        font-weight: 600;
        font-size: 14px;
        color: var(--text);
        overflow-wrap: anywhere;
      }
      .answer-box {
        background: rgba(255, 255, 255, 0.06);
        border: 1px solid var(--hairline);
        border-radius: 10px;
        padding: 10px 12px;
        color: var(--text);
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.05);
        overflow-wrap: anywhere;
        max-height: 220px;
        overflow-y: auto;
      }
      #answer-type {
        color: var(--accent);
        text-transform: none;
        letter-spacing: 0.02em;
        font-weight: 500;
      }
      details {
        margin-top: 10px;
        border-top: 1px solid rgba(255, 255, 255, 0.07);
        padding-top: 8px;
        font-size: 12px;
        color: var(--text-2);
      }
      details::details-content {
        block-size: 0;
        overflow: clip;
        transition: block-size 200ms ease, content-visibility 200ms allow-discrete;
      }
      details[open]::details-content {
        block-size: auto;
      }
      summary {
        display: flex;
        align-items: center;
        gap: 6px;
        list-style: none;
        cursor: pointer;
        padding: 2px 0;
        border-radius: 6px;
        font-size: 10.5px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: var(--text-3);
        transition: color 150ms ease;
      }
      summary::-webkit-details-marker {
        display: none;
      }
      summary::after {
        content: "";
        margin-left: auto;
        width: 6px;
        height: 6px;
        border-right: 1.5px solid currentColor;
        border-bottom: 1.5px solid currentColor;
        transform: rotate(45deg) translate(-2px, -2px);
        transition: transform 200ms ease;
      }
      details[open] > summary::after {
        transform: rotate(225deg) translate(-2px, -2px);
      }
      summary:hover {
        color: var(--text-2);
      }
      .sum-meta {
        text-transform: none;
        letter-spacing: 0;
        font-weight: 400;
        font-variant-numeric: tabular-nums;
        color: var(--text-2);
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
      .live-speech-box {
        margin-top: 6px;
        font-size: 12px;
        color: var(--text-2);
        font-style: italic;
        overflow-wrap: anywhere;
        max-height: 90px;
        overflow-y: auto;
      }
      .source-excerpt {
        margin-top: 6px;
        padding: 8px 10px;
        background: rgba(255, 255, 255, 0.05);
        border-radius: 10px;
        border: 1px solid rgba(255, 255, 255, 0.08);
        color: var(--text-2);
        white-space: pre-wrap;
        overflow-wrap: anywhere;
        max-height: 150px;
        overflow-y: auto;
      }
      .doc-banner {
        display: none;
        margin-top: 10px;
        padding: 6px 9px;
        border-radius: 8px;
        font-size: 11.5px;
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid var(--hairline);
        color: var(--text-2);
      }
      .doc-banner.ok {
        color: var(--accent);
        border-color: rgba(142, 230, 196, 0.3);
      }
      .doc-banner.err {
        color: var(--danger);
        border-color: rgba(255, 138, 122, 0.3);
      }
      .controls {
        display: flex;
        gap: 6px;
        margin-top: 12px;
      }
      .btn {
        flex: 1;
        background: rgba(255, 255, 255, 0.06);
        color: var(--text);
        border: 1px solid var(--hairline);
        border-radius: 10px;
        padding: 6px 8px;
        font-size: 11.5px;
        font-weight: 600;
        white-space: nowrap;
        transition: background 150ms ease, border-color 150ms ease;
      }
      .btn:hover {
        background: rgba(255, 255, 255, 0.11);
        border-color: rgba(255, 255, 255, 0.2);
      }
      .btn.stop {
        color: var(--danger);
        background: rgba(255, 138, 122, 0.1);
        border-color: rgba(255, 138, 122, 0.28);
      }
      .btn.stop:hover {
        background: rgba(255, 138, 122, 0.2);
      }
      @media (prefers-reduced-motion: reduce) {
        *,
        *::before,
        *::after,
        details::details-content {
          transition: none !important;
        }
      }
    </style>
    <div class="card" id="overlay-card">
      <div class="top-bar" id="overlay-drag-handle" title="Drag to move ContextCue anywhere on the screen">
        <span class="brand"><span class="drag-grip" aria-hidden="true">⋮⋮</span>Context<b>Cue</b></span>
        <div class="badges">
          <button
            id="btn-upload-doc"
            class="chip-btn hide-min"
            type="button"
            title="Upload a PDF, DOCX, or TXT document directly from Google Meet"
          >
            Add document
          </button>
          <input
            id="overlay-file-input"
            type="file"
            accept=".pdf,.docx,.txt,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,text/plain"
            style="display: none;"
          />
          <button
            id="policy-pill"
            class="chip-btn hide-min"
            type="button"
            title="Click to switch answer mode (Auto, Doc-only, Gen-only)"
          >
            Policy: Auto
          </button>
          <span class="pill" id="status-pill">Idle (Ready)</span>
          <button
            id="btn-minimize"
            class="icon-btn"
            type="button"
            aria-expanded="true"
            aria-label="Minimize ContextCue"
            title="Minimize"
          >
            <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 10l4-4 4 4" /></svg>
          </button>
        </div>
      </div>
      <div class="body">
        <div class="body-inner">
          <div id="overlay-doc-banner" class="doc-banner"></div>

          <div class="section-label">Question</div>
          <div class="question-box" id="question-text">
            Waiting for a question in Google Meet...
          </div>

          <div class="section-label">Answer <span id="answer-type">Listening</span></div>
          <div class="answer-box" id="answer-text">
            Ask a question out loud in the call to get an automatic local answer here.
          </div>

          <details id="live-details">
            <summary><span>Live heard speech</span><span class="sum-meta" id="stt-meta">Waiting...</span></summary>
            <div class="live-speech-box" id="live-speech-text">
              Listening for speech in Google Meet...
            </div>
          </details>

          <details id="source-details" style="display: none;">
            <summary><span class="sum-meta" id="source-summary">Source</span></summary>
            <div class="source-excerpt" id="source-excerpt"></div>
          </details>

          <div class="controls">
            <button class="btn" id="btn-pause" type="button">Pause</button>
            <button class="btn stop" id="btn-stop" type="button">Stop</button>
            <button class="btn" id="btn-dismiss" type="button">Dismiss</button>
            <button class="btn" id="btn-clear" type="button">Clear queue</button>
          </div>
        </div>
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

  const overlayCard = shadow.getElementById("overlay-card") as HTMLElement;
  const dragHandle = shadow.getElementById("overlay-drag-handle") as HTMLElement;
  const btnMinimize = shadow.getElementById("btn-minimize") as HTMLButtonElement;

  let isDragging = false;
  let dragOffsetX = 0;
  let dragOffsetY = 0;

  function clampPosition(left: number, top: number): { left: number; top: number } {
    const rect = host.getBoundingClientRect();
    const width = rect.width || 360;
    const height = rect.height || 56;
    const maxLeft = Math.max(8, window.innerWidth - width - 8);
    const maxTop = Math.max(8, window.innerHeight - height - 8);
    return {
      left: Math.min(Math.max(8, left), maxLeft),
      top: Math.min(Math.max(8, top), maxTop),
    };
  }

  function applyFixedCoordinates(left: number, top: number): void {
    const clamped = clampPosition(left, top);
    host.style.left = `${Math.round(clamped.left)}px`;
    host.style.top = `${Math.round(clamped.top)}px`;
    host.style.right = "auto";
    host.style.bottom = "auto";
  }

  dragHandle.addEventListener("pointerdown", (e: PointerEvent) => {
    const target = e.target as HTMLElement | null;
    if (target && target.closest("button, input, summary, a")) {
      return;
    }
    if (e.button !== 0) {
      return;
    }
    const rect = host.getBoundingClientRect();
    isDragging = true;
    dragOffsetX = e.clientX - rect.left;
    dragOffsetY = e.clientY - rect.top;
    dragHandle.classList.add("dragging");
    dragHandle.setPointerCapture(e.pointerId);
    e.preventDefault();
  });

  dragHandle.addEventListener("pointermove", (e: PointerEvent) => {
    if (!isDragging) return;
    applyFixedCoordinates(e.clientX - dragOffsetX, e.clientY - dragOffsetY);
  });

  function finishDrag(e: PointerEvent): void {
    if (!isDragging) return;
    isDragging = false;
    dragHandle.classList.remove("dragging");
    if (dragHandle.hasPointerCapture(e.pointerId)) {
      dragHandle.releasePointerCapture(e.pointerId);
    }
    const rect = host.getBoundingClientRect();
    void chrome.storage.local.set({
      overlayPosition: { left: Math.round(rect.left), top: Math.round(rect.top) },
    });
  }

  dragHandle.addEventListener("pointerup", finishDrag);
  dragHandle.addEventListener("pointercancel", finishDrag);

  window.addEventListener("resize", () => {
    if (host.style.left && host.style.top && host.style.left !== "auto") {
      const rect = host.getBoundingClientRect();
      applyFixedCoordinates(rect.left, rect.top);
    }
  });

  void chrome.storage.local.get(["overlayPosition"]).then((data) => {
    const pos = data?.overlayPosition as { left?: number; top?: number } | undefined;
    if (pos && typeof pos.left === "number" && typeof pos.top === "number") {
      applyFixedCoordinates(pos.left, pos.top);
    }
  });

  btnMinimize.addEventListener("click", () => {
    const minimized = overlayCard.classList.toggle("min");
    btnMinimize.setAttribute("aria-expanded", String(!minimized));
    btnMinimize.setAttribute("aria-label", minimized ? "Expand ContextCue" : "Minimize ContextCue");
    btnMinimize.title = minimized ? "Expand" : "Minimize";
    if (host.style.left && host.style.top && host.style.left !== "auto") {
      const rect = host.getBoundingClientRect();
      applyFixedCoordinates(rect.left, rect.top);
    }
  });

  btnUploadDoc.addEventListener("click", () => {
    overlayFileInput.click();
  });

  overlayFileInput.addEventListener("change", async () => {
    const file = overlayFileInput.files?.[0];
    if (!file) return;
    overlayDocBanner.style.display = "block";
    overlayDocBanner.className = "doc-banner";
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
        overlayDocBanner.className = "doc-banner err";
        overlayDocBanner.textContent = `Upload failed: ${data.detail || res.statusText}`;
      } else {
        const doc = data.document;
        overlayDocBanner.className = "doc-banner ok";
        overlayDocBanner.textContent = `Document ready: ${doc.filename} (${doc.page_count} page(s), v${doc.version})`;
      }
    } catch (err) {
      overlayDocBanner.className = "doc-banner err";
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
          // Collapsed by default whenever a new question/answer arrives; expands on click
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
