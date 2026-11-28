import os
import time
from dataclasses import dataclass
import numpy as np
from backend.app.config import settings

# Domain vocabulary prompt so Whisper accurately recognizes common technical and project acronyms/terms
# without hallucinating ("SQL" instead of "school"/"script", "HTTP" instead of "Astrid 3B", "TCP", "UDP", etc.)
DEFAULT_INITIAL_PROMPT = (
    "Meeting transcript with clear questions about computer science and event planning: "
    "SQL, primary key, relational database, HTTP, Hypertext Transfer Protocol, TCP, UDP, "
    "API, JSON, Wi-Fi, winter society event, spring coding hackathon, stalls, catering budget, "
    "Sara Ahmed, team tables."
)


@dataclass
class TranscriptionResult:
    text: str
    duration_audio_s: float
    inference_ms: int
    model_name: str
    device: str
    compute_type: str


class LocalWhisperSTT:
    def __init__(self) -> None:
        self.model_name: str = os.getenv("STT_MODEL", "base.en")
        self.device: str = os.getenv("STT_DEVICE", "cpu")
        self.compute_type: str = os.getenv("STT_COMPUTE_TYPE", "int8")
        self._model = None
        self.load_time_ms: int | None = None

    @property
    def is_ready(self) -> bool:
        return self._model is not None

    def ensure_loaded(self) -> None:
        if self._model is not None:
            return
        from faster_whisper import WhisperModel

        t0 = time.perf_counter()
        self._model = WhisperModel(
            self.model_name,
            device=self.device,
            compute_type=self.compute_type,
            cpu_threads=6,
        )
        self.load_time_ms = int((time.perf_counter() - t0) * 1000)

    def transcribe_pcm16(
        self,
        pcm16_bytes: bytes,
        sample_rate: int = 16000,
        custom_prompt: str | None = None,
    ) -> TranscriptionResult:
        """
        Transcribes raw 16 kHz mono Int16 PCM bytes on CPU (int8).
        """
        if sample_rate != 16000:
            raise ValueError(f"Expected 16000 Hz PCM audio, got {sample_rate} Hz")

        self.ensure_loaded()
        samples_i16 = np.frombuffer(pcm16_bytes, dtype=np.int16)
        if samples_i16.size == 0:
            return TranscriptionResult(
                text="",
                duration_audio_s=0.0,
                inference_ms=0,
                model_name=self.model_name,
                device=self.device,
                compute_type=self.compute_type,
            )

        audio_f32 = samples_i16.astype(np.float32) / 32768.0
        # Remove DC offset
        audio_f32 = audio_f32 - float(np.mean(audio_f32))

        # RMS-based Automatic Gain Control (AGC) + soft dynamic range limiter:
        # Boosts quiet/normal-volume speech up to a clear, consistent level (target RMS ~0.12, max gain 12x)
        # while soft-limiting loud peaks with tanh so loud words don't prevent quiet words from being heard.
        rms = float(np.sqrt(np.mean(audio_f32 ** 2)))
        if rms > 0.002:
            target_rms = 0.12
            gain = min(12.0, max(1.0, target_rms / rms))
            audio_f32 = np.tanh(audio_f32 * gain).astype(np.float32)

        duration_s = round(samples_i16.size / float(sample_rate), 2)
        prompt = custom_prompt if custom_prompt else DEFAULT_INITIAL_PROMPT

        t0 = time.perf_counter()
        segments, _info = self._model.transcribe(
            audio_f32,
            language="en",
            beam_size=2,
            best_of=2,
            temperature=0.0,
            condition_on_previous_text=False,
            initial_prompt=prompt,
            vad_filter=False,
            no_speech_threshold=0.75,
            log_prob_threshold=-1.0,
            compression_ratio_threshold=2.2,
            repetition_penalty=1.1,
        )
        text = " ".join(seg.text.strip() for seg in segments if seg.text.strip()).strip()
        inference_ms = int((time.perf_counter() - t0) * 1000)

        return TranscriptionResult(
            text=text,
            duration_audio_s=duration_s,
            inference_ms=inference_ms,
            model_name=self.model_name,
            device=self.device,
            compute_type=self.compute_type,
        )


stt_engine = LocalWhisperSTT()
