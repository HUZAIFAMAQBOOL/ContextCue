let activeStream: MediaStream | null = null;
let activeAudioContext: AudioContext | null = null;
let sourceNode: MediaStreamAudioSourceNode | null = null;
let workletNode: AudioWorkletNode | null = null;
let activeSocket: WebSocket | null = null;
let isExplicitlyStopping = false;

async function stopAudioCapture(): Promise<void> {
  isExplicitlyStopping = true;
  if (activeSocket) {
    try {
      if (activeSocket.readyState === WebSocket.OPEN) {
        activeSocket.send(
          JSON.stringify({
            protocol_version: "1",
            type: "control",
            seq: 1,
            timestamp_ms: Date.now(),
            action: "stop",
          })
        );
      }
      activeSocket.close();
    } catch {
      // Ignore socket close errors
    }
    activeSocket = null;
  }

  if (workletNode) {
    try {
      workletNode.port.onmessage = null;
      workletNode.disconnect();
    } catch {
      // Ignore disconnect errors
    }
    workletNode = null;
  }

  if (sourceNode) {
    try {
      sourceNode.disconnect();
    } catch {
      // Ignore disconnect errors during cleanup
    }
    sourceNode = null;
  }

  if (activeAudioContext) {
    try {
      await activeAudioContext.close();
    } catch {
      // Ignore already-closed errors
    }
    activeAudioContext = null;
  }

  if (activeStream) {
    for (const track of activeStream.getTracks()) {
      track.stop();
    }
    activeStream = null;
  }

  const passthroughAudio = document.getElementById("tab-passthrough-audio") as HTMLAudioElement | null;
  if (passthroughAudio) {
    passthroughAudio.srcObject = null;
  }
}

async function startAudioCapture(
  streamId: string,
  wsUrl: string
): Promise<{ ok: boolean; sampleRate?: number; error?: string }> {
  await stopAudioCapture();
  isExplicitlyStopping = false;

  try {
    const mediaConstraints: MediaStreamConstraints = {
      audio: {
        mandatory: {
          chromeMediaSource: "tab",
          chromeMediaSourceId: streamId,
        },
      } as unknown as MediaTrackConstraints,
      video: false,
    };

    const stream = await navigator.mediaDevices.getUserMedia(mediaConstraints);
    activeStream = stream;

    // 1. Play captured tab audio at original native sampleRate (48kHz) via an <audio> element
    // so the user hears the Google Meet call with zero resampling artifacts.
    let passthroughAudio = document.getElementById("tab-passthrough-audio") as HTMLAudioElement | null;
    if (!passthroughAudio) {
      passthroughAudio = document.createElement("audio");
      passthroughAudio.id = "tab-passthrough-audio";
      passthroughAudio.autoplay = true;
      document.body.appendChild(passthroughAudio);
    }
    passthroughAudio.srcObject = stream;
    void passthroughAudio.play().catch(() => {
      // Ignore autoplay warnings in offscreen document
    });

    // 2. Use Chromium's native C++ sinc resampler (`sampleRate: 16000`) to downsample cleanly to 16 kHz
    const audioCtx = new AudioContext({ sampleRate: 16000 });
    activeAudioContext = audioCtx;
    const source = audioCtx.createMediaStreamSource(stream);
    sourceNode = source;

    const workletUrl = chrome.runtime.getURL("pcm-worklet-processor.js");
    await audioCtx.audioWorklet.addModule(workletUrl);
    const processorNode = new AudioWorkletNode(audioCtx, "pcm-16k-worklet");
    workletNode = processorNode;
    source.connect(processorNode);

    // 3. Connect WebSocket to local FastAPI service (127.0.0.1:8765)
    const ws = new WebSocket(wsUrl);
    ws.binaryType = "arraybuffer";
    activeSocket = ws;

    processorNode.port.onmessage = (event: MessageEvent<ArrayBuffer>) => {
      if (ws.readyState === WebSocket.OPEN) {
        ws.send(event.data);
      }
    };

    ws.onmessage = (event: MessageEvent) => {
      try {
        const msg = JSON.parse(String(event.data));
        void chrome.runtime.sendMessage({
          type: "OFFSCREEN_BACKEND_EVENT",
          event: msg,
        });
      } catch {
        // Ignore non-JSON messages
      }
    };

    ws.onerror = () => {
      if (isExplicitlyStopping) return;
      void chrome.runtime.sendMessage({
        type: "OFFSCREEN_BACKEND_EVENT",
        event: {
          type: "error",
          recoverable: false,
          message: "Backend disconnected (127.0.0.1:8765 unreachable). Restart the companion service and click Start.",
        },
      });
    };

    ws.onclose = (closeEvt: CloseEvent) => {
      if (isExplicitlyStopping) return;
      void chrome.runtime.sendMessage({
        type: "OFFSCREEN_BACKEND_EVENT",
        event: {
          type: "ws_closed",
          code: closeEvt.code,
          reason: closeEvt.reason || "Backend connection lost",
          message: "Backend disconnected (127.0.0.1:8765 stopped). Restart the companion service and click Start.",
        },
      });
    };

    const firstAudioTrack = stream.getAudioTracks()[0];
    if (firstAudioTrack) {
      firstAudioTrack.addEventListener("ended", () => {
        void stopAudioCapture();
        void chrome.runtime.sendMessage({
          type: "OFFSCREEN_CAPTURE_ENDED",
        });
      });
    }

    return {
      ok: true,
      sampleRate: audioCtx.sampleRate,
    };
  } catch (err) {
    await stopAudioCapture();
    return {
      ok: false,
      error: err instanceof Error ? err.message : String(err),
    };
  }
}

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (message?.target !== "offscreen") {
    return false;
  }

  if (message.type === "OFFSCREEN_START_CAPTURE") {
    void startAudioCapture(String(message.streamId || ""), String(message.wsUrl || "")).then((res) =>
      sendResponse(res)
    );
    return true;
  }

  if (message.type === "OFFSCREEN_STOP_CAPTURE") {
    void stopAudioCapture().then(() => sendResponse({ ok: true }));
    return true;
  }

  if (message.type === "OFFSCREEN_CONTROL" && activeSocket?.readyState === WebSocket.OPEN) {
    activeSocket.send(
      JSON.stringify({
        protocol_version: "1",
        type: "control",
        seq: Date.now(),
        timestamp_ms: Date.now(),
        action: String(message.action || "pause"),
      })
    );
    sendResponse({ ok: true });
    return true;
  }

  return false;
});
