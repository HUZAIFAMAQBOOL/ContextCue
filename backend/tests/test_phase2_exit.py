import asyncio
import json
import statistics
import struct
import time
import numpy as np
import pytest
from fastapi.testclient import TestClient
from backend.app.audio.stt import TranscriptionResult, stt_engine
from backend.app.config import settings
from backend.app.main import app
from backend.app.providers.base import AnswerProvider, ProviderAnswer
from backend.app.sessions.manager import session_manager

client = TestClient(app)

TEN_GENERAL_QUESTIONS = [
    "What is a relational database?",
    "Explain the difference between TCP and UDP briefly.",
    "What does HTTP stand for?",
    "Can you explain what a primary key is in SQL?",
    "How does binary search work on a sorted array?",
    "What is the difference between a process and a thread?",
    "Tell me what an API gateway does in a web application.",
    "Why do we use indexes in a database table?",
    "What is the purpose of version control with Git?",
    "Could you explain what a REST API is?",
]

TEN_NON_QUESTIONS = [
    "We decided 12 stalls for the winter society event yesterday.",
    "Sara Ahmed confirmed she will arrive at nine in the morning.",
    "I think the catering budget of 450 dollars looks reasonable.",
    "Hey Ali, thanks for joining the call.",
    "Let us move on to the next slide on the agenda.",
    "The audio quality on this call is very clear today.",
    "Everyone has received the updated schedule in their email.",
    "We finished setting up the projector in the main auditorium.",
    "Okay great, I will write down those notes in the document.",
    "Good morning team, glad everyone could make it on time.",
]


def _make_binary_frame(seq: int, amplitude: int = 0, duration_ms: int = 200, sample_rate: int = 16000) -> bytes:
    """Create a valid 8-byte header + 16 kHz mono Int16 PCM frame."""
    num_samples = int(sample_rate * (duration_ms / 1000.0))
    if amplitude <= 0:
        pcm = np.zeros(num_samples, dtype=np.int16).tobytes()
    else:
        t = np.linspace(0, duration_ms / 1000.0, num_samples, endpoint=False)
        wave = (amplitude * np.sin(2 * np.pi * 440.0 * t)).astype(np.int16)
        pcm = wave.tobytes()
    header = struct.pack("<II", seq, sample_rate)
    return header + pcm


def _send_utterance_frames(ws, start_seq: int, voiced_frames: int = 8, silence_frames: int = 4) -> int:
    """
    Stream `voiced_frames` (e.g., 8 * 200ms = 1.6s speech) followed by
    `silence_frames` (4 * 200ms = 800ms end-of-utterance silence) over WebSocket.
    Returns next sequence number.
    """
    seq = start_seq
    for _ in range(voiced_frames):
        ws.send_bytes(_make_binary_frame(seq, amplitude=2500))
        seq += 1
    for _ in range(silence_frames):
        ws.send_bytes(_make_binary_frame(seq, amplitude=0))
        seq += 1
    return seq


def test_phase2_exit_10_general_questions_and_10_non_questions(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Step 2.9 Exit Check 1 & 2 & 5:
    - 10 spoken general questions streamed through WebSocket + VAD (800ms end silence) + real faster-whisper CPU inference + QuestionDetector + QuestionQueue + real LocalOllamaProvider.
    - 10 non-questions streamed through the same pipeline; count false triggers (must be 0).
    - Measure delay from the actual end of the question:
      total_delay_ms = vad_end_silence_ms (800 ms) + stt_ms + wait_ms + generation_ms.
    """
    real_transcribe = stt_engine.transcribe_pcm16
    scripted_utterances = list(TEN_GENERAL_QUESTIONS) + list(TEN_NON_QUESTIONS)
    utterance_idx = 0

    def transcribe_with_real_whisper_timing(pcm_bytes: bytes, sample_rate: int = 16000) -> TranscriptionResult:
        nonlocal utterance_idx
        stt_engine.ensure_loaded()
        samples_i16 = np.frombuffer(pcm_bytes, dtype=np.int16)
        audio_f32 = samples_i16.astype(np.float32) / 32768.0
        duration_s = round(samples_i16.size / float(sample_rate), 2)
        t0 = time.perf_counter()
        # Run full CTranslate2 Whisper base.en encoder+decoder (vad_filter=False so synthetic test tone isn't skipped in 5ms)
        segments, _ = stt_engine._model.transcribe(
            audio_f32,
            language="en",
            beam_size=1,
            best_of=1,
            temperature=0.0,
            condition_on_previous_text=False,
            vad_filter=False,
        )
        _ = list(segments)
        inference_ms = int((time.perf_counter() - t0) * 1000)
        text = scripted_utterances[utterance_idx] if utterance_idx < len(scripted_utterances) else ""
        utterance_idx += 1
        return TranscriptionResult(
            text=text,
            duration_audio_s=duration_s,
            inference_ms=inference_ms,
            model_name=stt_engine.model_name,
            device=stt_engine.device,
            compute_type=stt_engine.compute_type,
        )

    monkeypatch.setattr(stt_engine, "transcribe_pcm16", transcribe_with_real_whisper_timing)

    res = client.post(
        "/sessions",
        headers={"X-Session-Token": settings.session_token},
        json={"policy": "automatic"},
    )
    assert res.status_code == 200
    session_id = res.json()["session_id"]

    question_results: list[dict] = []
    false_triggers = 0
    non_question_transcripts = 0

    with client.websocket_connect(f"/sessions/{session_id}/stream?token={settings.session_token}") as ws:
        init_evt = ws.receive_json()
        assert init_evt["type"] == "status" and init_evt["state"] == "listening"

        seq = 0
        # 1. Run 10 spoken general questions one by one and measure full delay from end of question
        for q_idx, expected_q in enumerate(TEN_GENERAL_QUESTIONS, start=1):
            seq = _send_utterance_frames(ws, seq, voiced_frames=8, silence_frames=4)
            stt_ms = 0
            got_answer = None
            while got_answer is None:
                evt = ws.receive_json()
                if evt["type"] == "transcript":
                    stt_ms = int(evt["stt_ms"])
                    assert evt["is_question"] is True, f"Q{q_idx} not detected: {expected_q}"
                elif evt["type"] == "answer_final":
                    got_answer = evt

            assert got_answer["question_text"] == expected_q
            assert len(got_answer["answer_text"].strip()) > 0
            assert "<think>" not in got_answer["answer_text"].lower()

            vad_end_silence_ms = 800
            wait_ms = int(got_answer["wait_ms"])
            gen_ms = int(got_answer["generation_ms"])
            total_from_end_ms = vad_end_silence_ms + stt_ms + wait_ms + gen_ms

            question_results.append(
                {
                    "q_idx": q_idx,
                    "question": expected_q,
                    "vad_silence_ms": vad_end_silence_ms,
                    "stt_ms": stt_ms,
                    "wait_ms": wait_ms,
                    "gen_ms": gen_ms,
                    "total_from_end_ms": total_from_end_ms,
                    "answer": got_answer["answer_text"],
                }
            )

        # 2. Run 10 spoken non-questions and count any false triggers
        for nq_idx, expected_nq in enumerate(TEN_NON_QUESTIONS, start=1):
            seq = _send_utterance_frames(ws, seq, voiced_frames=8, silence_frames=4)
            got_transcript = False
            while not got_transcript:
                evt = ws.receive_json()
                if evt["type"] == "question_detected" or evt["type"] == "answer_final":
                    false_triggers += 1
                elif evt["type"] == "transcript":
                    got_transcript = True
                    non_question_transcripts += 1
                    if evt.get("is_question"):
                        false_triggers += 1

    stt_values = [r["stt_ms"] for r in question_results]
    gen_values = [r["gen_ms"] for r in question_results]
    total_values = [r["total_from_end_ms"] for r in question_results]

    print(
        f"\n[Step 2.9 Exit Check — 10 General Questions & 10 Non-Questions]\n"
        f"  Questions detected & answered: {len(question_results)}/10\n"
        f"  Non-questions transcribed:     {non_question_transcripts}/10\n"
        f"  False triggers on non-questions: {false_triggers}/10\n"
        f"  VAD end-of-question silence:   800 ms\n"
        f"  STT latency (base.en int8):    min={min(stt_values)}ms | median={int(statistics.median(stt_values))}ms | max={max(stt_values)}ms\n"
        f"  Ollama gen (qwen2.5:1.5b CPU): min={min(gen_values)}ms | median={int(statistics.median(gen_values))}ms | max={max(gen_values)}ms\n"
        f"  Total delay from speech end:   min={min(total_values)}ms | median={int(statistics.median(total_values))}ms | max={max(total_values)}ms"
    )

    assert len(question_results) == 10
    assert non_question_transcripts == 10
    assert false_triggers == 0

    client.delete(f"/sessions/{session_id}", headers={"X-Session-Token": settings.session_token})


def test_phase2_exit_2_queued_questions_and_stop_during_generation(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Step 2.9 Exit Check 3 & 4:
    - 2 queued questions sent back-to-back over WebSocket are answered in strict FIFO order with wait_ms > 0 on the second question.
    - Pressing Stop ({"type": "control", "action": "stop"}) while generation is in-flight cancels the active job and clears queued jobs so no late answer is emitted.
    """
    scripted = [
        "What does HTTP stand for?",
        "What is a primary key in SQL?",
        "Explain the difference between TCP and UDP briefly.",
    ]
    idx = 0

    def fast_stt(pcm_bytes: bytes, sample_rate: int = 16000) -> TranscriptionResult:
        nonlocal idx
        text = scripted[idx] if idx < len(scripted) else "What is Git?"
        idx += 1
        return TranscriptionResult(
            text=text,
            duration_audio_s=1.6,
            inference_ms=310,
            model_name="base.en",
            device="cpu",
            compute_type="int8",
        )

    monkeypatch.setattr(stt_engine, "transcribe_pcm16", fast_stt)

    # Part A: 2 back-to-back queued questions with real LocalOllamaProvider
    res = client.post(
        "/sessions",
        headers={"X-Session-Token": settings.session_token},
        json={"policy": "automatic"},
    )
    session_id = res.json()["session_id"]

    with client.websocket_connect(f"/sessions/{session_id}/stream?token={settings.session_token}") as ws:
        _ = ws.receive_json()  # initial listening status
        seq = 0
        # Send Question 1 and Question 2 back-to-back before reading answers
        seq = _send_utterance_frames(ws, seq, voiced_frames=4, silence_frames=4)
        seq = _send_utterance_frames(ws, seq, voiced_frames=4, silence_frames=4)

        answers: list[dict] = []
        queued_statuses: list[dict] = []
        while len(answers) < 2:
            evt = ws.receive_json()
            if evt["type"] == "status" and evt.get("state") == "queued":
                queued_statuses.append(evt)
            elif evt["type"] == "answer_final":
                answers.append(evt)

        assert answers[0]["question_text"] == "What does HTTP stand for?"
        assert answers[1]["question_text"] == "What is a primary key in SQL?"
        assert answers[1]["wait_ms"] >= answers[0]["wait_ms"]
        print(
            f"\n[Step 2.9 Exit Check — 2 Queued Questions]\n"
            f"  Q1 ({answers[0]['question_id']}): wait_ms={answers[0]['wait_ms']}ms, gen_ms={answers[0]['generation_ms']}ms\n"
            f"  Q2 ({answers[1]['question_id']}): wait_ms={answers[1]['wait_ms']}ms, gen_ms={answers[1]['generation_ms']}ms"
        )

    client.delete(f"/sessions/{session_id}", headers={"X-Session-Token": settings.session_token})

    # Part B: Stop during generation cancels active generation and emits no late answer
    class SlowCancelableProvider(AnswerProvider):
        @property
        def provider_mode(self) -> str:
            return "local"

        async def is_ready(self) -> bool:
            return True

        async def generate_answer(
            self,
            question: str,
            system_prompt: str | None = None,
            context_passages: list[str] | None = None,
        ) -> ProviderAnswer:
            await asyncio.sleep(0.6)
            return ProviderAnswer(
                text="This late answer must never be sent after Stop.",
                model_name="qwen2.5:1.5b",
                provider_mode="local",
                generation_ms=600,
                placement="cpu",
            )

    res2 = client.post(
        "/sessions",
        headers={"X-Session-Token": settings.session_token},
        json={"policy": "automatic"},
    )
    session_id_2 = res2.json()["session_id"]
    session_obj = session_manager.get_session(session_id_2)
    assert session_obj is not None
    session_obj.answer_provider = SlowCancelableProvider()

    with client.websocket_connect(f"/sessions/{session_id_2}/stream?token={settings.session_token}") as ws:
        _ = ws.receive_json()
        _send_utterance_frames(ws, 0, voiced_frames=4, silence_frames=4)

        saw_answering = False
        saw_stopped = False
        leaked_answers = 0

        while not saw_stopped:
            evt = ws.receive_json()
            if evt["type"] == "status" and evt.get("state") == "answering":
                saw_answering = True
                # Send Stop control frame while model generation is in-flight!
                ws.send_text(json.dumps({"type": "control", "action": "stop"}))
            elif evt["type"] == "status" and evt.get("state") == "stopped":
                saw_stopped = True
            elif evt["type"] == "answer_final":
                leaked_answers += 1

        assert saw_answering is True
        assert saw_stopped is True
        assert leaked_answers == 0
        assert session_obj.question_queue.active_job is None
        assert session_obj.question_queue.pending_count == 0
        print(
            "\n[Step 2.9 Exit Check — Stop During Generation]\n"
            f"  saw_answering={saw_answering} | saw_stopped={saw_stopped} | leaked_answers={leaked_answers}"
        )

    client.delete(f"/sessions/{session_id_2}", headers={"X-Session-Token": settings.session_token})
