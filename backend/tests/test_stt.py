import numpy as np
from backend.app.audio.stt import stt_engine


def test_faster_whisper_base_en_loads_and_transcribes_pcm16() -> None:
    # Generate 2.0 seconds of 16 kHz mono PCM silence/low-level noise to benchmark CPU latency
    rng = np.random.default_rng(42)
    pcm_i16 = (rng.normal(0, 40, size=16000 * 2)).astype(np.int16)
    res = stt_engine.transcribe_pcm16(pcm_i16.tobytes(), sample_rate=16000)

    assert stt_engine.is_ready is True
    assert res.model_name in ("distil-small.en", "base.en", "small.en")
    assert res.device == "cpu"
    assert res.compute_type == "int8"
    assert res.duration_audio_s == 2.0
    assert res.inference_ms > 0
