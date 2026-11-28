import struct
import time
import uuid
from collections import deque
from dataclasses import dataclass, field
from backend.app.audio.vad import SpeechBufferVAD, UtteranceDeduplicator
from backend.app.detection.queue import QuestionQueue
from backend.app.providers.base import AnswerProvider
from backend.app.providers.ollama_provider import ollama_provider


@dataclass
class SessionState:
    session_id: str
    policy: str = "automatic"
    collection_id: str | None = None
    provider: str = "local"
    created_at_ms: int = field(default_factory=lambda: int(time.time() * 1000))
    frames_received: int = 0
    samples_received: int = 0
    last_seq: int = -1
    seq_gaps: int = 0
    is_paused: bool = False
    pcm_buffer: bytearray = field(default_factory=bytearray)
    last_transcript: str = ""
    vad: SpeechBufferVAD = field(default_factory=SpeechBufferVAD)
    deduplicator: UtteranceDeduplicator = field(default_factory=UtteranceDeduplicator)
    question_queue: QuestionQueue = field(default_factory=QuestionQueue)
    rolling_transcript: deque[str] = field(default_factory=lambda: deque(maxlen=10))
    answer_provider: AnswerProvider = field(default_factory=lambda: ollama_provider)
    utterances_transcribed: int = 0
    duplicates_suppressed: int = 0
    questions_answered: int = 0
    timing_records: list[dict] = field(default_factory=list)

    @property
    def duration_seconds(self) -> float:
        return round(self.samples_received / 16000.0, 2)


class SessionManager:
    def __init__(self) -> None:
        self._sessions: dict[str, SessionState] = {}

    def create_session(
        self,
        policy: str = "automatic",
        collection_id: str | None = None,
        provider: str = "local",
    ) -> SessionState:
        session_id = f"sess_{uuid.uuid4().hex[:10]}"
        state = SessionState(
            session_id=session_id,
            policy=policy,
            collection_id=collection_id,
            provider=provider,
        )
        self._sessions[session_id] = state
        return state

    def get_session(self, session_id: str) -> SessionState | None:
        return self._sessions.get(session_id)

    def update_policy(self, session_id: str, policy: str) -> SessionState:
        sess = self._sessions.get(session_id)
        if not sess:
            raise KeyError(f"Session '{session_id}' not found.")
        sess.policy = policy
        return sess

    def delete_session(self, session_id: str) -> bool:
        sess = self._sessions.pop(session_id, None)
        if sess is not None:
            # Reset all in-memory rolling context, VAD buffers, deduplicator, and queued questions
            sess.rolling_transcript.clear()
            sess.pcm_buffer.clear()
            sess.timing_records.clear()
            sess.last_transcript = ""
            sess.vad.reset()
            sess.question_queue.cancel_all()
            return True
        return False


def parse_binary_audio_frame(payload: bytes) -> tuple[int, int, int]:
    """
    Validates an incoming binary audio frame per shared/protocol.md:
    - Bytes 0..3: uint32 little-endian sequence number
    - Bytes 4..7: uint32 little-endian sample rate (must be 16000)
    - Bytes 8..N: int16 little-endian mono PCM samples (even byte count)
    Returns (seq, sample_rate, sample_count).
    """
    if len(payload) < 8:
        raise ValueError(f"Audio frame too short ({len(payload)} bytes; minimum 8-byte header required).")

    pcm_bytes = len(payload) - 8
    if pcm_bytes % 2 != 0:
        raise ValueError(f"PCM payload byte length ({pcm_bytes}) must be a multiple of 2 (Int16).")

    seq, sample_rate = struct.unpack("<II", payload[:8])
    if sample_rate != 16000:
        raise ValueError(f"Invalid audio sample_rate={sample_rate}; expected 16000 Hz.")

    sample_count = pcm_bytes // 2
    return seq, sample_rate, sample_count


session_manager = SessionManager()
