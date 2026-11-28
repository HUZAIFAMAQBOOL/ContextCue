import asyncio
import json
import time
import numpy as np
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from backend.app.audio.stt import stt_engine
from backend.app.config import settings
from backend.app.detection.detector import question_detector
from backend.app.retrieval.routing import execute_routed_question, normalize_policy
from backend.app.retrieval.store import document_store
from backend.app.sessions.manager import parse_binary_audio_frame, session_manager

ws_router = APIRouter()

# Step 1.6: Transcribe every 3.0 seconds of active speech (16000 Hz * 2 bytes * 3s = 96000 bytes)
CHUNK_BYTES_3S = 16000 * 2 * 3
MIN_SPEECH_RMS = 180.0


def has_voice_energy(pcm_bytes: bytes, threshold: float = MIN_SPEECH_RMS) -> bool:
    samples = np.frombuffer(pcm_bytes, dtype=np.int16)
    if samples.size == 0:
        return False
    rms = float(np.sqrt(np.mean(samples.astype(np.float32) ** 2)))
    return rms >= threshold


@ws_router.websocket("/sessions/{session_id}/stream")
async def session_audio_stream(websocket: WebSocket, session_id: str) -> None:
    origin = websocket.headers.get("origin")
    if origin and not settings.is_origin_allowed(origin):
        await websocket.close(code=1008, reason="Origin not allowed")
        return

    token = websocket.query_params.get("token") or websocket.headers.get("x-session-token")
    if not token or token != settings.session_token:
        await websocket.close(code=1008, reason="Invalid session token")
        return

    session = session_manager.get_session(session_id)
    if not session:
        await websocket.close(code=1008, reason="Unknown session_id")
        return

    await websocket.accept()
    event_seq = 1
    send_lock = asyncio.Lock()
    cpu_inference_lock = asyncio.Lock()
    worker_task: asyncio.Task | None = None

    async def send_event(event_type: str, extra: dict) -> None:
        nonlocal event_seq
        async with send_lock:
            msg = {
                "protocol_version": "1",
                "session_id": session_id,
                "type": event_type,
                "seq": event_seq,
                "timestamp_ms": int(time.time() * 1000),
                **extra,
            }
            event_seq += 1
            await websocket.send_json(msg)

    async def process_question_queue() -> None:
        """
        Step 2.4 & 2.5: Drains the session's FIFO QuestionQueue one job at a time
        using the session's AnswerProvider (`LocalOllamaProvider` by default),
        including the short rolling transcript snapshot.
        """
        while True:
            job = session.question_queue.start_next()
            if job is None:
                break

            wait_ms = job.wait_ms()
            await send_event(
                "status",
                {
                    "state": "answering",
                    "detail": f"Answering question (waited {wait_ms}ms)...",
                    "question_id": job.question_id,
                    "question_text": job.question_text,
                    "wait_ms": wait_ms,
                    "pending_count": session.question_queue.pending_count,
                },
            )

            try:
                active_policy = normalize_policy(session.policy)

                # If model is not ready, check if we can still satisfy document_only/automatic via direct excerpt
                # or immediately abstain in document_only when no passage supports the question.
                if active_policy == "general_only" and not await session.answer_provider.is_ready():
                    session.question_queue.finish_active(job.question_id)
                    await send_event(
                        "error",
                        {
                            "recoverable": True,
                            "question_id": job.question_id,
                            "message": (
                                f"Local model '{getattr(session.answer_provider, 'model_name', 'qwen2.5:1.5b')}' "
                                "is not ready in Ollama. Run 'ollama serve' and 'ollama pull qwen2.5:1.5b'."
                            ),
                        },
                    )
                    continue

                async with cpu_inference_lock:
                    if active_policy == "automatic" and not await session.answer_provider.is_ready():
                        ranked_chunks = document_store.search_passages(job.question_text, top_k=1)
                        if not ranked_chunks:
                            session.question_queue.finish_active(job.question_id)
                            await send_event(
                                "error",
                                {
                                    "recoverable": True,
                                    "question_id": job.question_id,
                                    "message": (
                                        f"Local model '{getattr(session.answer_provider, 'model_name', 'qwen2.5:1.5b')}' "
                                        "is not ready in Ollama. Run 'ollama serve' and 'ollama pull qwen2.5:1.5b'."
                                    ),
                                },
                            )
                            continue
                    routed = await execute_routed_question(
                        question=job.question_text,
                        policy=active_policy,
                        store=document_store,
                        provider=session.answer_provider,
                        top_k=3,
                        recent_context=job.transcript_snapshot,
                    )

                # Check if Stop or Cancel was pressed while the LLM was generating
                if job.cancelled or session.question_queue.active_job is not job:
                    continue

                session.question_queue.finish_active(job.question_id)
                session.questions_answered += 1
                timings_ms = {
                    "eos_wait": job.eos_wait_ms,
                    "stt": job.stt_ms,
                    "queue_wait": wait_ms,
                    "retrieval": routed.retrieval_ms,
                    "generation": routed.generation_ms,
                    "display": 1,
                    "total_from_speech_end": job.eos_wait_ms + job.stt_ms + wait_ms + routed.retrieval_ms + routed.generation_ms + 1,
                }
                session.timing_records.append(
                    {
                        "question_id": job.question_id,
                        "question_text": job.question_text,
                        "mode": routed.mode,
                        "policy": routed.policy,
                        **timings_ms,
                    }
                )
                print(
                    f"[Step 2.5/4.2 Auto Answer] session={session_id} policy={routed.policy} qid={job.question_id} "
                    f"label={routed.mode} sources={len(routed.sources)} timings_ms={timings_ms} "
                    f"q={job.question_text!r} a={routed.text!r}",
                    flush=True,
                )
                await send_event(
                    "answer_final",
                    {
                        "question_id": job.question_id,
                        "question_text": job.question_text,
                        "answer_text": routed.text,
                        "label": routed.mode,
                        "mode": routed.mode,
                        "policy": routed.policy,
                        "provider_mode": routed.provider_mode,
                        "model_name": routed.model_name,
                        "sources": routed.sources,
                        "wait_ms": wait_ms,
                        "retrieval_ms": routed.retrieval_ms,
                        "generation_ms": routed.generation_ms,
                        "timings_ms": timings_ms,
                        "pending_count": session.question_queue.pending_count,
                    },
                )
            except Exception as gen_err:
                session.question_queue.finish_active(job.question_id)
                await send_event(
                    "error",
                    {
                        "recoverable": True,
                        "question_id": job.question_id,
                        "message": f"Local model generation failed: {gen_err}",
                    },
                )

        if not session.is_paused and session.question_queue.active_job is None:
            await send_event(
                "status",
                {
                    "state": "listening",
                    "detail": f"Listening ({session.duration_seconds:.1f}s)",
                    "frames_received": session.frames_received,
                    "duration_seconds": session.duration_seconds,
                    "pending_count": session.question_queue.pending_count,
                },
            )

    def ensure_queue_worker_running() -> None:
        nonlocal worker_task
        if worker_task is None or worker_task.done():
            worker_task = asyncio.create_task(process_question_queue())

    await send_event(
        "status",
        {
            "state": "listening",
            "detail": "WebSocket connected (16 kHz mono PCM stream active)",
            "frames_received": session.frames_received,
            "duration_seconds": session.duration_seconds,
        },
    )

    try:
        while True:
            message = await websocket.receive()
            if message.get("type") == "websocket.disconnect":
                break

            if "bytes" in message and message["bytes"] is not None:
                raw_bytes: bytes = message["bytes"]
                try:
                    seq, sample_rate, sample_count = parse_binary_audio_frame(raw_bytes)
                except ValueError as exc:
                    await send_event(
                        "error",
                        {
                            "recoverable": True,
                            "message": str(exc),
                        },
                    )
                    continue

                if session.is_paused:
                    continue

                if session.last_seq != -1 and seq != session.last_seq + 1:
                    session.seq_gaps += 1
                session.last_seq = seq
                session.frames_received += 1
                session.samples_received += sample_count

                pcm_slice = raw_bytes[8:]
                utterance = session.vad.process_frame(pcm_slice)

                # Step 2.1 & 2.2: Transcribe complete utterances (after 800ms pause or 15s cap) and deduplicate
                if utterance is not None:
                    await send_event(
                        "status",
                        {
                            "state": "transcribing",
                            "detail": (
                                f"Transcribing utterance ({utterance.duration_s:.1f}s, "
                                f"speech={utterance.speech_ms}ms)..."
                            ),
                            "frames_received": session.frames_received,
                            "duration_seconds": session.duration_seconds,
                        },
                    )
                    try:
                        vocab_prompt = document_store.get_vocabulary_hint()
                        async with cpu_inference_lock:
                            stt_res = await asyncio.to_thread(
                                stt_engine.transcribe_pcm16,
                                utterance.pcm_bytes,
                                16000,
                                vocab_prompt,
                            )
                        cleaned_text = stt_res.text.strip()
                        if cleaned_text:
                            if session.deduplicator.is_duplicate(cleaned_text):
                                session.duplicates_suppressed += 1
                                print(
                                    f"[Step 2.2 Dedup] Suppressed duplicate utterance: {cleaned_text!r}",
                                    flush=True,
                                )
                            else:
                                session.last_transcript = cleaned_text
                                session.utterances_transcribed += 1
                                session.rolling_transcript.append(cleaned_text)
                                det = question_detector.detect(cleaned_text)
                                print(
                                    f"[Step 2.1/2.2 Final Utterance] session={session_id} "
                                    f"dur={utterance.duration_s:.2f}s stt_ms={stt_res.inference_ms} "
                                    f"is_question={det.is_question_or_request} ({det.reason}) "
                                    f"text={cleaned_text!r}",
                                    flush=True,
                                )
                                await send_event(
                                    "transcript",
                                    {
                                        "is_final": True,
                                        "text": cleaned_text,
                                        "stt_ms": stt_res.inference_ms,
                                        "utterance_duration_s": utterance.duration_s,
                                        "speech_ms": utterance.speech_ms,
                                        "is_question": det.is_question_or_request,
                                    },
                                )

                                # Step 2.3–2.5: If utterance is a question/request, enqueue the extracted question sentence
                                if det.is_question_or_request:
                                    enq = session.question_queue.enqueue(
                                        question_text=det.normalized_text or cleaned_text,
                                        transcript_snapshot=list(session.rolling_transcript),
                                        stt_ms=stt_res.inference_ms,
                                        eos_wait_ms=session.vad.end_silence_ms,
                                    )
                                    if enq.accepted and enq.job is not None:
                                        await send_event(
                                            "question_detected",
                                            {
                                                "question_id": enq.job.question_id,
                                                "question_text": enq.job.question_text,
                                                "queue_position": enq.position,
                                                "reason": det.reason,
                                            },
                                        )
                                        if session.question_queue.active_job is not None:
                                            await send_event(
                                                "status",
                                                {
                                                    "state": "queued",
                                                    "detail": f"Queued (#{enq.position} waiting)",
                                                    "question_id": enq.job.question_id,
                                                    "question_text": enq.job.question_text,
                                                    "pending_count": session.question_queue.pending_count,
                                                },
                                            )
                                        ensure_queue_worker_running()
                                    elif enq.overflow:
                                        await send_event(
                                            "error",
                                            {
                                                "recoverable": True,
                                                "overflow": True,
                                                "message": enq.message,
                                            },
                                        )
                    except Exception as stt_err:
                        print(f"[Step 2.1 STT Warning] {stt_err}", flush=True)

                # Log and report status every 5 frames (~1.0 second of 16 kHz audio)
                if session.frames_received == 1 or session.frames_received % 5 == 0:
                    print(
                        f"[Step 1.4 Audio] session={session_id} seq={seq} rate={sample_rate}Hz "
                        f"frames={session.frames_received} duration={session.duration_seconds:.2f}s "
                        f"gaps={session.seq_gaps}",
                        flush=True,
                    )
                    if session.question_queue.active_job is None:
                        await send_event(
                            "status",
                            {
                                "state": "listening",
                                "detail": f"Streaming 16kHz PCM: {session.duration_seconds:.1f}s ({session.frames_received} frames)",
                                "frames_received": session.frames_received,
                                "duration_seconds": session.duration_seconds,
                                "sample_rate": sample_rate,
                            },
                        )

            elif "text" in message and message["text"] is not None:
                try:
                    data = json.loads(message["text"])
                except json.JSONDecodeError:
                    await send_event("error", {"recoverable": True, "message": "Invalid JSON control frame"})
                    continue

                if data.get("type") == "control":
                    action = data.get("action")
                    if action == "pause":
                        session.is_paused = True
                        await send_event("status", {"state": "paused", "detail": "Paused"})
                    elif action == "resume":
                        session.is_paused = False
                        await send_event("status", {"state": "listening", "detail": "Resumed listening"})
                    elif action == "clear_queue":
                        cleared = session.question_queue.clear_pending()
                        await send_event(
                            "status",
                            {
                                "state": "answering" if session.question_queue.active_job else "listening",
                                "detail": f"Cleared {cleared} queued question(s)",
                                "pending_count": 0,
                            },
                        )
                    elif action == "set_policy":
                        raw_pol = data.get("policy")
                        try:
                            session.policy = normalize_policy(raw_pol)
                            await send_event(
                                "status",
                                {
                                    "state": "answering" if session.question_queue.active_job else ("paused" if session.is_paused else "listening"),
                                    "detail": f"Policy set to {session.policy}",
                                    "policy": session.policy,
                                },
                            )
                        except ValueError as exc:
                            await send_event("error", {"recoverable": True, "message": str(exc)})
                    elif action == "stop":
                        session.question_queue.cancel_all()
                        if worker_task and not worker_task.done():
                            worker_task.cancel()
                        await send_event("status", {"state": "stopped", "detail": "Stopped by client"})
                        break
                    else:
                        await send_event(
                            "error",
                            {
                                "recoverable": True,
                                "message": f"Unknown control action '{action}'.",
                            },
                        )
                else:
                    await send_event(
                        "error",
                        {
                            "recoverable": True,
                            "message": f"Unsupported message type '{data.get('type')}'.",
                        },
                    )
    except WebSocketDisconnect:
        pass
    finally:
        session.question_queue.cancel_all()
        if worker_task and not worker_task.done():
            worker_task.cancel()
