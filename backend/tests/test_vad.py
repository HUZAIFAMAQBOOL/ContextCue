import numpy as np
from backend.app.audio.vad import SpeechBufferVAD, UtteranceDeduplicator


def _make_pcm_frame(duration_ms: int = 200, amplitude: int = 0, sample_rate: int = 16000) -> bytes:
    """Helper to generate a 16 kHz Int16 mono PCM frame of silence or tone."""
    num_samples = int(sample_rate * (duration_ms / 1000.0))
    if amplitude <= 0:
        return np.zeros(num_samples, dtype=np.int16).tobytes()
    t = np.linspace(0, duration_ms / 1000.0, num_samples, endpoint=False)
    wave = (amplitude * np.sin(2 * np.pi * 440.0 * t)).astype(np.int16)
    return wave.tobytes()


def test_mid_sentence_pause_is_not_cut_in_half() -> None:
    """
    Step 2.1 verification: A question with a short mid-sentence pause (e.g. 400 ms)
    must NOT be cut in half; it should only emit once trailing silence reaches 800 ms.
    """
    vad = SpeechBufferVAD(end_silence_ms=800, min_speech_ms=400, max_utterance_s=15.0)
    voiced_frame = _make_pcm_frame(200, amplitude=2500)
    silent_frame = _make_pcm_frame(200, amplitude=0)

    # First half of question: 1.0s of speech (5 frames)
    for _ in range(5):
        assert vad.process_frame(voiced_frame) is None

    # Mid-sentence pause: 400 ms of silence (2 frames < 800 ms threshold)
    assert vad.process_frame(silent_frame) is None
    assert vad.process_frame(silent_frame) is None
    assert vad.in_speech is True  # Still buffering the same utterance!

    # Second half of question: 1.0s of speech (5 frames)
    for _ in range(5):
        assert vad.process_frame(voiced_frame) is None

    # End of question: 800 ms of trailing silence (4 frames)
    assert vad.process_frame(silent_frame) is None
    assert vad.process_frame(silent_frame) is None
    assert vad.process_frame(silent_frame) is None
    chunk = vad.process_frame(silent_frame)

    assert chunk is not None
    assert chunk.forced_by_max_len is False
    assert chunk.speech_ms == 2000  # 10 voiced frames * 200 ms
    assert chunk.trailing_silence_ms == 800
    assert chunk.duration_s >= 3.2  # 2.0s speech + 0.4s mid-pause + 0.8s end-silence


def test_short_noise_click_is_ignored() -> None:
    """A single 200 ms noise spike (< 400 ms min_speech_ms) should be discarded on silence."""
    vad = SpeechBufferVAD(end_silence_ms=800, min_speech_ms=400)
    voiced_frame = _make_pcm_frame(200, amplitude=2500)
    silent_frame = _make_pcm_frame(200, amplitude=0)

    assert vad.process_frame(voiced_frame) is None
    for _ in range(4):
        assert vad.process_frame(silent_frame) is None
    assert vad.in_speech is False


def test_max_utterance_length_forces_flush() -> None:
    """Continuous speech reaching max_utterance_s (e.g. 3.0s in test) flushes cleanly."""
    vad = SpeechBufferVAD(end_silence_ms=800, min_speech_ms=400, max_utterance_s=3.0)
    voiced_frame = _make_pcm_frame(200, amplitude=2500)

    emitted = None
    for _ in range(15):  # 15 * 200 ms = 3.0s
        res = vad.process_frame(voiced_frame)
        if res is not None:
            emitted = res
            break

    assert emitted is not None
    assert emitted.forced_by_max_len is True
    assert emitted.duration_s >= 3.0


def test_utterance_deduplicator_suppresses_repeats() -> None:
    """Step 2.2 verification: Identical or near-identical transcripts are suppressed within window."""
    dedup = UtteranceDeduplicator(window_seconds=15.0)

    assert dedup.is_duplicate("How many stalls were approved for the winter event?", now_s=100.0) is False
    # Exact repeat with different punctuation/case 2 seconds later
    assert dedup.is_duplicate("how many stalls were approved for the winter event", now_s=102.0) is True
    # Distinct question
    assert dedup.is_duplicate("What is a relational database?", now_s=103.0) is False
    # After 16 seconds (> 15s window), asking the first question again is allowed
    assert dedup.is_duplicate("How many stalls were approved for the winter event?", now_s=119.0) is False
