from collections import deque
from dataclasses import dataclass, field
import re
import time
import numpy as np


@dataclass
class UtteranceChunk:
    """Completed speech utterance ready for final transcription."""

    pcm_bytes: bytes
    duration_s: float
    speech_ms: int
    trailing_silence_ms: int
    forced_by_max_len: bool = False


class UtteranceDeduplicator:
    """
    Step 2.2: Suppresses duplicate or near-identical final transcripts within a time window
    so the same spoken question never triggers two answers.
    """

    def __init__(self, window_seconds: float = 15.0, max_history: int = 10) -> None:
        self.window_seconds = window_seconds
        self._recent: deque[tuple[str, float]] = deque(maxlen=max_history)

    @staticmethod
    def normalize(text: str) -> str:
        lowered = text.lower().strip()
        cleaned = re.sub(r"[^a-z0-9\s]", "", lowered)
        return re.sub(r"\s+", " ", cleaned).strip()

    def is_duplicate(self, text: str, now_s: float | None = None) -> bool:
        norm = self.normalize(text)
        if not norm:
            return True

        now = time.monotonic() if now_s is None else now_s
        # Purge expired entries
        while self._recent and (now - self._recent[0][1]) > self.window_seconds:
            self._recent.popleft()

        for prev_norm, _ts in self._recent:
            if norm == prev_norm:
                return True
            # Also catch minor prefix/suffix Whisper repeats if at least 12 chars long
            if len(norm) >= 12 and (norm in prev_norm or prev_norm in norm):
                shorter = min(len(norm), len(prev_norm))
                longer = max(len(norm), len(prev_norm))
                if shorter / longer >= 0.85:
                    return True

        self._recent.append((norm, now))
        return False


@dataclass
class SpeechBufferVAD:
    """
    Step 2.1: CPU Voice Activity Detection & speech utterance buffering.
    - Tolerates natural mid-sentence pauses up to `end_silence_ms` (default 800 ms = 4 frames of 200 ms)
      so a question with a short pause in the middle is NOT cut in half.
    - Keeps a 1-frame pre-roll buffer so the first consonant of a question is never clipped.
    - Enforces `max_utterance_s` (default 15.0 s) so nonstop talking flushes cleanly.
    - Requires at least `min_speech_ms` (default 400 ms) of active speech to avoid coughing/clicks.
    """

    sample_rate: int = 16000
    rms_threshold: float = 95.0
    continuation_rms_threshold: float = 55.0
    end_silence_ms: int = 600
    min_speech_ms: int = 400
    max_utterance_s: float = 12.0

    in_speech: bool = False
    speech_ms: int = 0
    silence_ms: int = 0
    _pre_roll: deque[bytes] = field(default_factory=lambda: deque(maxlen=3))
    _buffer: bytearray = field(default_factory=bytearray)

    @staticmethod
    def frame_rms(pcm_bytes: bytes) -> float:
        samples = np.frombuffer(pcm_bytes, dtype=np.int16)
        if samples.size == 0:
            return 0.0
        return float(np.sqrt(np.mean(samples.astype(np.float32) ** 2)))

    @property
    def buffered_seconds(self) -> float:
        return round(len(self._buffer) / (self.sample_rate * 2.0), 2)

    def reset(self) -> None:
        self.in_speech = False
        self.speech_ms = 0
        self.silence_ms = 0
        self._pre_roll.clear()
        self._buffer.clear()

    def process_frame(self, pcm_bytes: bytes) -> UtteranceChunk | None:
        """
        Ingests a mono 16 kHz Int16 PCM frame (typically 200 ms = 6400 bytes).
        Returns an `UtteranceChunk` ONLY when an utterance finishes (either by trailing silence
        >= `end_silence_ms` or by reaching `max_utterance_s`). Otherwise returns None.
        """
        if not pcm_bytes:
            return None

        frame_samples = len(pcm_bytes) // 2
        frame_ms = int(round((frame_samples / float(self.sample_rate)) * 1000))
        rms = self.frame_rms(pcm_bytes)

        if not self.in_speech:
            if rms >= self.rms_threshold:
                self.in_speech = True
                self.speech_ms = frame_ms
                self.silence_ms = 0
                self._buffer.clear()
                for pre_frame in self._pre_roll:
                    self._buffer.extend(pre_frame)
                self._pre_roll.clear()
                self._buffer.extend(pcm_bytes)
            else:
                # Keep the 3 most recent silent frames (600ms) as pre-roll so soft initial words ("Can you", "What is") aren't clipped
                self._pre_roll.append(pcm_bytes)
            return None

        # Currently inside an active utterance: use hysteresis (lower continuation threshold)
        # so soft trailing words ("...Persian Empire", "...3 plus 2") keep the utterance open.
        is_voiced = rms >= min(self.rms_threshold, self.continuation_rms_threshold)
        self._buffer.extend(pcm_bytes)
        if is_voiced:
            self.speech_ms += frame_ms
            self.silence_ms = 0
        else:
            self.silence_ms += frame_ms

        total_duration_s = len(self._buffer) / (self.sample_rate * 2.0)

        # Case 1: Speaker paused for >= end_silence_ms -> end of utterance
        if self.silence_ms >= self.end_silence_ms:
            if self.speech_ms >= self.min_speech_ms:
                chunk = UtteranceChunk(
                    pcm_bytes=bytes(self._buffer),
                    duration_s=round(total_duration_s, 2),
                    speech_ms=self.speech_ms,
                    trailing_silence_ms=self.silence_ms,
                    forced_by_max_len=False,
                )
                self.reset()
                return chunk
            # Too short (e.g. brief click/noise) — discard
            self.reset()
            return None

        # Case 2: Reached maximum utterance length -> force flush
        if total_duration_s >= self.max_utterance_s:
            chunk = UtteranceChunk(
                pcm_bytes=bytes(self._buffer),
                duration_s=round(total_duration_s, 2),
                speech_ms=self.speech_ms,
                trailing_silence_ms=self.silence_ms,
                forced_by_max_len=True,
            )
            self.reset()
            return chunk

        return None
