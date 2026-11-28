class Pcm16kWorkletProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.targetRate = 16000;
    // Send 3200 samples per frame = 200ms of 16kHz audio
    this.frameSamples = 3200;
    this.outBuffer = new Int16Array(this.frameSamples);
    this.outIndex = 0;
    this.seq = 0;
    this.readPos = 0;
    this.prevSample = 0;
  }

  process(inputs) {
    const input = inputs[0];
    if (!input || input.length === 0) {
      return true;
    }

    const ch0 = input[0];
    const ch1 = input.length > 1 ? input[1] : null;
    const len = ch0.length;
    if (len === 0) {
      return true;
    }

    // Mix down to mono float32
    const mono = new Float32Array(len);
    if (ch1) {
      for (let i = 0; i < len; i++) {
        mono[i] = 0.5 * (ch0[i] + ch1[i]);
      }
    } else {
      mono.set(ch0);
    }

    // Anti-aliased boxcar averaging + linear interpolation downsampler (e.g. 48000 Hz -> 16000 Hz)
    // Averaging over the decimation window removes high-frequency aliasing (>8 kHz) that makes sibilants
    // ("SQL", "HTTP", "TCP", "stalls") sound muddy to Whisper.
    const ratio = sampleRate / this.targetRate;
    let pos = this.readPos;

    while (pos < len) {
      const startIdx = Math.floor(pos);
      const endIdx = Math.min(len, Math.ceil(pos + ratio));
      let sum = 0;
      let count = 0;
      for (let k = startIdx; k < endIdx; k++) {
        sum += mono[k];
        count += 1;
      }
      const sample = count > 0 ? sum / count : mono[startIdx];

      const clamped = Math.max(-1, Math.min(1, sample));
      this.outBuffer[this.outIndex++] = clamped < 0 ? clamped * 32768 : clamped * 32767;

      if (this.outIndex >= this.frameSamples) {
        this.emitFrame();
        this.outIndex = 0;
      }

      pos += ratio;
    }

    this.readPos = pos - len;
    this.prevSample = mono[len - 1];
    return true;
  }

  emitFrame() {
    // 8-byte little-endian header: [uint32 seq, uint32 sampleRate=16000] + Int16 PCM payload
    const byteLength = 8 + this.frameSamples * 2;
    const arrayBuffer = new ArrayBuffer(byteLength);
    const view = new DataView(arrayBuffer);
    view.setUint32(0, this.seq, true);
    view.setUint32(4, this.targetRate, true);

    const pcmTarget = new Int16Array(arrayBuffer, 8, this.frameSamples);
    pcmTarget.set(this.outBuffer);

    this.seq += 1;
    this.port.postMessage(arrayBuffer, [arrayBuffer]);
  }
}

registerProcessor("pcm-16k-worklet", Pcm16kWorkletProcessor);
