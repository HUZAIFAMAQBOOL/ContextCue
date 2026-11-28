interface StoredAssistantState {
  isRunning: boolean;
  isPaused?: boolean;
  policy?: "automatic" | "document_only" | "general_only";
  uiState?: "idle" | "listening" | "transcribing" | "queued" | "answering" | "paused" | "error";
  statusText: string;
  sessionId?: string;
  capturedTabId?: number;
  sampleRate?: number;
  framesReceived?: number;
  durationSeconds?: number;
  lastTranscript?: string;
  lastSttMs?: number;
  lastIsQuestion?: boolean;
  lastQuestionId?: string;
  lastQuestionText?: string;
  lastAnswerText?: string;
  lastAnswerLabel?: string;
  lastSourceSummary?: string;
  lastSourceExcerpt?: string;
  lastGenerationMs?: number;
  lastWaitMs?: number;
  pendingCount?: number;
  errorText?: string;
}

const BACKEND_HTTP = "http://127.0.0.1:8765";
const BACKEND_WS = "ws://127.0.0.1:8765";
const OFFSCREEN_DOCUMENT_PATH = "src/offscreen/offscreen.html";

const DEFAULT_STATE: StoredAssistantState = {
  isRunning: false,
  statusText: "Idle (Ready)",
};

// Synchronously mutated in-memory state so rapid WebSocket events (transcript, question_detected,
// status, answer_final) never overwrite each other due to async chrome.storage.local race conditions.
let liveState: StoredAssistantState = { ...DEFAULT_STATE };
let stateLoaded = false;

async function getStoredState(): Promise<StoredAssistantState> {
  if (stateLoaded) {
    return liveState;
  }
  const data = await chrome.storage.local.get(["assistantState"]);
  if (data.assistantState && typeof data.assistantState.isRunning === "boolean") {
    liveState = data.assistantState as StoredAssistantState;
  }
  stateLoaded = true;
  return liveState;
}

async function commitAndBroadcastState(next: StoredAssistantState): Promise<StoredAssistantState> {
  liveState = next;
  stateLoaded = true;
  await chrome.storage.local.set({ assistantState: next });
  await broadcastToMeetTabs(next);
  return next;
}

async function getSessionToken(): Promise<string> {
  const data = await chrome.storage.local.get(["sessionToken"]);
  return typeof data.sessionToken === "string" && data.sessionToken.trim()
    ? data.sessionToken.trim()
    : "local-dev-token-8765";
}

async function ensureOffscreenDocument(): Promise<void> {
  const offscreenUrl = chrome.runtime.getURL(OFFSCREEN_DOCUMENT_PATH);
  const existingContexts = await chrome.runtime.getContexts({
    contextTypes: [chrome.runtime.ContextType.OFFSCREEN_DOCUMENT],
    documentUrls: [offscreenUrl],
  });

  if (existingContexts.length > 0) {
    return;
  }

  await chrome.offscreen.createDocument({
    url: OFFSCREEN_DOCUMENT_PATH,
    reasons: [chrome.offscreen.Reason.USER_MEDIA],
    justification: "Capture Google Meet tab audio, resample to 16kHz PCM, and stream to local companion app.",
  });
}

async function closeOffscreenDocumentIfPresent(): Promise<void> {
  const offscreenUrl = chrome.runtime.getURL(OFFSCREEN_DOCUMENT_PATH);
  const existingContexts = await chrome.runtime.getContexts({
    contextTypes: [chrome.runtime.ContextType.OFFSCREEN_DOCUMENT],
    documentUrls: [offscreenUrl],
  });

  if (existingContexts.length > 0) {
    try {
      await chrome.offscreen.closeDocument();
    } catch {
      // Ignore if already closing
    }
  }
}

async function broadcastToMeetTabs(state: StoredAssistantState): Promise<void> {
  const tabs = await chrome.tabs.query({ url: "https://meet.google.com/*" });
  for (const tab of tabs) {
    if (tab.id !== undefined) {
      try {
        await chrome.tabs.sendMessage(tab.id, {
          type: "OVERLAY_STATE_UPDATE",
          ...state,
        });
      } catch {
        // Content script may not be ready on a tab that is still loading
      }
    }
  }
}

async function findTargetMeetTab(): Promise<chrome.tabs.Tab | null> {
  const activeTabs = await chrome.tabs.query({ active: true, lastFocusedWindow: true });
  for (const tab of activeTabs) {
    if (tab.id !== undefined && tab.url && tab.url.startsWith("https://meet.google.com/")) {
      return tab;
    }
  }
  const meetTabs = await chrome.tabs.query({ url: "https://meet.google.com/*" });
  return meetTabs.find((t) => t.id !== undefined) ?? null;
}

async function getSavedPolicy(): Promise<"automatic" | "document_only" | "general_only"> {
  const data = await chrome.storage.local.get(["answerPolicy"]);
  const raw = typeof data.answerPolicy === "string" ? data.answerPolicy : "automatic";
  if (raw === "document_only" || raw === "general_only") {
    return raw;
  }
  return "automatic";
}

async function startMeetTabCapture(requestedPolicy?: string): Promise<StoredAssistantState> {
  const targetTab = await findTargetMeetTab();
  if (!targetTab || targetTab.id === undefined) {
    const errState: StoredAssistantState = {
      isRunning: false,
      statusText: "Open a Google Meet tab first",
      errorText: "No active https://meet.google.com/* tab found.",
    };
    return await commitAndBroadcastState(errState);
  }

  try {
    const token = await getSessionToken();
    const policy =
      requestedPolicy === "document_only" || requestedPolicy === "general_only"
        ? requestedPolicy
        : await getSavedPolicy();

    // 1. Create backend session via POST /sessions
    const sessRes = await fetch(`${BACKEND_HTTP}/sessions`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Session-Token": token,
      },
      body: JSON.stringify({ policy, provider: "local" }),
    });

    if (!sessRes.ok) {
      throw new Error(`Backend POST /sessions failed (HTTP ${sessRes.status})`);
    }
    const sessData = (await sessRes.json()) as { session_id: string };
    const sessionId = sessData.session_id;
    const wsUrl = `${BACKEND_WS}/sessions/${encodeURIComponent(sessionId)}/stream?token=${encodeURIComponent(token)}`;

    // 2. Ensure offscreen document and request tabCapture streamId
    await ensureOffscreenDocument();

    const streamId = await new Promise<string>((resolve, reject) => {
      chrome.tabCapture.getMediaStreamId({ targetTabId: targetTab.id }, (id) => {
        if (chrome.runtime.lastError || !id) {
          reject(new Error(chrome.runtime.lastError?.message || "Failed to obtain tabCapture streamId."));
        } else {
          resolve(id);
        }
      });
    });

    // 3. Start AudioWorklet 16 kHz resampler + WebSocket stream inside offscreen document
    const offscreenRes = (await chrome.runtime.sendMessage({
      target: "offscreen",
      type: "OFFSCREEN_START_CAPTURE",
      streamId,
      wsUrl,
    })) as { ok: boolean; sampleRate?: number; error?: string } | undefined;

    if (!offscreenRes || !offscreenRes.ok) {
      throw new Error(offscreenRes?.error || "Offscreen document failed to start audio capture.");
    }

    // Step 2.7: Reset all previous session answers/transcripts so old answers NEVER appear in a new session
    const nextState: StoredAssistantState = {
      isRunning: true,
      isPaused: false,
      policy,
      uiState: "listening",
      statusText: "Listening (0.0s)",
      sessionId,
      capturedTabId: targetTab.id,
      sampleRate: offscreenRes.sampleRate,
      framesReceived: 0,
      durationSeconds: 0,
      pendingCount: 0,
      lastTranscript: undefined,
      lastSttMs: undefined,
      lastIsQuestion: undefined,
      lastQuestionId: undefined,
      lastQuestionText: undefined,
      lastAnswerText: undefined,
      lastAnswerLabel: undefined,
      lastSourceSummary: undefined,
      lastSourceExcerpt: undefined,
      lastGenerationMs: undefined,
      lastWaitMs: undefined,
      errorText: undefined,
    };
    return await commitAndBroadcastState(nextState);
  } catch (err) {
    await closeOffscreenDocumentIfPresent();
    const errMsg = err instanceof Error ? err.message : String(err);
    const failState: StoredAssistantState = {
      isRunning: false,
      isPaused: false,
      uiState: "error",
      statusText: "Error: Backend Unreachable",
      errorText: errMsg,
    };
    return await commitAndBroadcastState(failState);
  }
}

async function stopMeetTabCapture(): Promise<StoredAssistantState> {
  const prevState = await getStoredState();

  try {
    await chrome.runtime.sendMessage({
      target: "offscreen",
      type: "OFFSCREEN_STOP_CAPTURE",
    });
  } catch {
    // Offscreen doc might already be closed
  }
  await closeOffscreenDocumentIfPresent();

  if (prevState.sessionId) {
    try {
      const token = await getSessionToken();
      await fetch(`${BACKEND_HTTP}/sessions/${encodeURIComponent(prevState.sessionId)}`, {
        method: "DELETE",
        headers: { "X-Session-Token": token },
      });
    } catch {
      // Ignore cleanup errors if backend was stopped
    }
  }

  const stoppedState: StoredAssistantState = {
    isRunning: false,
    isPaused: false,
    uiState: "idle",
    statusText: "Stopped (Context Reset)",
    sessionId: undefined,
    capturedTabId: undefined,
    framesReceived: 0,
    durationSeconds: 0,
    pendingCount: 0,
    lastTranscript: undefined,
    lastSttMs: undefined,
    lastIsQuestion: undefined,
    lastQuestionId: undefined,
    lastQuestionText: undefined,
    lastAnswerText: undefined,
    lastAnswerLabel: undefined,
    lastSourceSummary: undefined,
    lastSourceExcerpt: undefined,
    lastGenerationMs: undefined,
    lastWaitMs: undefined,
    errorText: undefined,
  };
  return await commitAndBroadcastState(stoppedState);
}

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (message?.type === "GET_ASSISTANT_STATE") {
    void getStoredState().then((state) => sendResponse(state));
    return true;
  }

  if (message?.type === "SET_ASSISTANT_STATE") {
    const shouldRun = Boolean(message.isRunning);
    const reqPolicy = typeof message.policy === "string" ? message.policy : undefined;
    if (shouldRun) {
      void startMeetTabCapture(reqPolicy).then((state) => sendResponse(state));
    } else {
      void stopMeetTabCapture().then((state) => sendResponse(state));
    }
    return true;
  }

  if (message?.type === "SET_ANSWER_POLICY") {
    const rawPol = String(message.policy || "automatic");
    const policy: "automatic" | "document_only" | "general_only" =
      rawPol === "document_only" || rawPol === "general_only" ? rawPol : "automatic";
    void (async () => {
      await chrome.storage.local.set({ answerPolicy: policy });
      if (liveState.isRunning && liveState.sessionId) {
        try {
          const token = await getSessionToken();
          await fetch(`${BACKEND_HTTP}/sessions/${encodeURIComponent(liveState.sessionId)}`, {
            method: "PATCH",
            headers: {
              "Content-Type": "application/json",
              "X-Session-Token": token,
            },
            body: JSON.stringify({ policy }),
          });
        } catch {
          // Ignore network error if backend temporarily unreachable
        }
      }
      const next = await commitAndBroadcastState({
        ...liveState,
        policy,
      });
      sendResponse(next);
    })();
    return true;
  }

  if (message?.type === "SEND_CONTROL_ACTION") {
    const action = String(message.action || "");
    if (!liveState.isRunning) {
      sendResponse(liveState);
      return false;
    }
    void chrome.runtime
      .sendMessage({
        target: "offscreen",
        type: "OFFSCREEN_CONTROL",
        action,
      })
      .catch(() => {
        // Ignore if offscreen not open
      });

    if (action === "pause") {
      void commitAndBroadcastState({
        ...liveState,
        isPaused: true,
        uiState: "paused",
        statusText: "Paused",
      }).then((s) => sendResponse(s));
      return true;
    }
    if (action === "resume") {
      void commitAndBroadcastState({
        ...liveState,
        isPaused: false,
        uiState: "listening",
        statusText: "Listening (Resumed)",
      }).then((s) => sendResponse(s));
      return true;
    }
    if (action === "clear_queue") {
      void commitAndBroadcastState({
        ...liveState,
        pendingCount: 0,
        statusText: "Queue cleared",
      }).then((s) => sendResponse(s));
      return true;
    }
    sendResponse(liveState);
    return false;
  }

  if (message?.type === "DISMISS_CURRENT_ANSWER") {
    const updated: StoredAssistantState = {
      ...liveState,
      lastQuestionId: undefined,
      lastQuestionText: undefined,
      lastAnswerText: undefined,
      lastAnswerLabel: undefined,
      lastSourceSummary: undefined,
      lastSourceExcerpt: undefined,
      errorText: undefined,
    };
    void commitAndBroadcastState(updated).then((s) => sendResponse(s));
    return true;
  }

  if (message?.type === "OFFSCREEN_BACKEND_EVENT" && message.event) {
    if (!liveState.isRunning) {
      return false;
    }
    const evt = message.event;
    if (evt.type === "ws_closed") {
      void closeOffscreenDocumentIfPresent();
      void commitAndBroadcastState({
        ...liveState,
        isRunning: false,
        isPaused: false,
        uiState: "error",
        statusText: "Error: Backend Disconnected",
        errorText: String(
          evt.message ||
            "Backend disconnected (127.0.0.1:8765 stopped). Restart the companion service and click Start."
        ),
      });
      return false;
    }
    if (evt.type === "status") {
      const rawState = String(evt.state || "listening");
      const mappedUiState: StoredAssistantState["uiState"] =
        rawState === "transcribing"
          ? "transcribing"
          : rawState === "queued"
          ? "queued"
          : rawState === "answering"
          ? "answering"
          : rawState === "paused"
          ? "paused"
          : "listening";
      void commitAndBroadcastState({
        ...liveState,
        isPaused: rawState === "paused" ? true : rawState === "listening" ? false : liveState.isPaused,
        uiState: mappedUiState,
        statusText: String(evt.detail || "Listening"),
        framesReceived: typeof evt.frames_received === "number" ? evt.frames_received : liveState.framesReceived,
        durationSeconds: typeof evt.duration_seconds === "number" ? evt.duration_seconds : liveState.durationSeconds,
        pendingCount: typeof evt.pending_count === "number" ? evt.pending_count : liveState.pendingCount,
        lastWaitMs: typeof evt.wait_ms === "number" ? evt.wait_ms : liveState.lastWaitMs,
      });
    } else if (evt.type === "transcript" && typeof evt.text === "string" && evt.text.trim()) {
      void commitAndBroadcastState({
        ...liveState,
        lastTranscript: evt.text.trim(),
        lastSttMs: typeof evt.stt_ms === "number" ? evt.stt_ms : undefined,
        lastIsQuestion: typeof evt.is_question === "boolean" ? evt.is_question : undefined,
      });
    } else if (evt.type === "question_detected" && typeof evt.question_text === "string") {
      const qPos = typeof evt.queue_position === "number" ? evt.queue_position : 1;
      const isQueuedBehindActive = qPos > 1 || liveState.uiState === "answering";
      void commitAndBroadcastState({
        ...liveState,
        uiState: isQueuedBehindActive ? "queued" : "answering",
        statusText: isQueuedBehindActive ? `Queued (#${qPos} waiting)` : "Answering...",
        lastQuestionId: typeof evt.question_id === "string" ? evt.question_id : liveState.lastQuestionId,
        lastQuestionText: evt.question_text,
        lastAnswerText: isQueuedBehindActive
          ? `Queued (#${qPos} in FIFO queue). Waiting for current answer to finish...`
          : "Generating local answer...",
        lastAnswerLabel: isQueuedBehindActive ? `Queued (#${qPos})` : "Answering...",
      });
    } else if (evt.type === "answer_final" && typeof evt.answer_text === "string") {
      const waitMs = typeof evt.wait_ms === "number" ? evt.wait_ms : 0;
      const genMs = typeof evt.generation_ms === "number" ? evt.generation_ms : 0;
      const pending = typeof evt.pending_count === "number" ? evt.pending_count : 0;
      const allSources = Array.isArray(evt.sources) ? evt.sources : [];
      const firstSource = allSources.length > 0 ? allSources[0] : null;
      const extraCount = allSources.length > 1 ? ` + ${allSources.length - 1} more` : "";
      const sourceSummary = firstSource
        ? `Show source (${firstSource.filename} — page ${firstSource.page}${extraCount})`
        : undefined;
      const sourceExcerpt =
        allSources.length > 0
          ? allSources
              .slice(0, 3)
              .map(
                (s: { filename?: string; page?: number; excerpt?: string }) =>
                  `[${s.filename || "doc"} p.${s.page ?? 1}] ${String(s.excerpt || "").trim()}`
              )
              .join("\n\n")
          : undefined;
      const labelDisplay =
        evt.label === "document_answer" && firstSource
          ? `Document answer (${firstSource.filename} p.${firstSource.page}, ${genMs} ms)`
          : evt.label === "source_excerpt" && firstSource
          ? `Source excerpt (${firstSource.filename} p.${firstSource.page})`
          : evt.label === "clarification"
          ? "Clarification needed"
          : evt.label === "abstain"
          ? `Abstained (${evt.policy || liveState.policy || "document_only"})`
          : evt.label === "general"
          ? `General answer (${evt.model_name || "local"}, gen ${genMs} ms)`
          : String(evt.label || "General answer");
      void commitAndBroadcastState({
        ...liveState,
        uiState: pending > 0 ? "queued" : "listening",
        statusText: pending > 0 ? `Queued (${pending} waiting)` : "Listening",
        lastQuestionId: typeof evt.question_id === "string" ? evt.question_id : liveState.lastQuestionId,
        lastQuestionText: typeof evt.question_text === "string" ? evt.question_text : liveState.lastQuestionText,
        lastAnswerText: evt.answer_text,
        lastAnswerLabel: labelDisplay,
        lastSourceSummary: sourceSummary,
        lastSourceExcerpt: sourceExcerpt,
        lastGenerationMs: genMs,
        lastWaitMs: waitMs,
        pendingCount: pending,
        errorText: undefined,
      });
    } else if (evt.type === "error" && typeof evt.message === "string") {
      void commitAndBroadcastState({
        ...liveState,
        uiState: "error",
        errorText: evt.message,
        statusText: evt.overflow ? "Error: Queue Full (5 waiting)" : "Error",
      });
    }
    return false;
  }

  if (message?.type === "OFFSCREEN_CAPTURE_ENDED") {
    void stopMeetTabCapture();
    return false;
  }

  return false;
});
