from collections import deque
from dataclasses import dataclass, field
import time
import uuid


@dataclass
class QuestionJob:
    """
    Step 2.4: A single detected spoken question waiting for or undergoing answering.
    Captures a frozen snapshot of the recent rolling transcript at the time the question was asked.
    """

    question_id: str
    question_text: str
    created_at_ms: int
    transcript_snapshot: list[str] = field(default_factory=list)
    stt_ms: int = 0
    eos_wait_ms: int = 800
    started_at_ms: int | None = None
    completed_at_ms: int | None = None
    cancelled: bool = False

    def wait_ms(self, now_ms: int | None = None) -> int:
        ref = self.started_at_ms if self.started_at_ms is not None else (
            int(time.time() * 1000) if now_ms is None else now_ms
        )
        return max(0, ref - self.created_at_ms)


@dataclass
class EnqueueResult:
    accepted: bool
    job: QuestionJob | None
    position: int
    overflow: bool = False
    message: str = ""


class QuestionQueue:
    """
    Step 2.4: FIFO question queue per session.
    - At most 1 active answer job at a time (`active_job`).
    - Up to `max_pending` (default 5) waiting jobs in FIFO order.
    - Every job gets a unique `question_id`, `created_at_ms`, and `transcript_snapshot`.
    - When pending jobs reach `max_pending`, returns `EnqueueResult(accepted=False, overflow=True)`
      so the backend sends a visible queue-overflow warning to the Meet overlay.
    - `cancel_all()` clears all pending jobs and marks any active job as `cancelled=True` on Stop.
    """

    def __init__(self, max_pending: int = 5) -> None:
        self.max_pending = max_pending
        self._pending: deque[QuestionJob] = deque()
        self.active_job: QuestionJob | None = None
        self.completed_count: int = 0
        self.overflow_count: int = 0

    @property
    def pending_count(self) -> int:
        return len(self._pending)

    @property
    def pending_jobs(self) -> list[QuestionJob]:
        return list(self._pending)

    def enqueue(
        self,
        question_text: str,
        transcript_snapshot: list[str] | None = None,
        now_ms: int | None = None,
        stt_ms: int = 0,
        eos_wait_ms: int = 800,
    ) -> EnqueueResult:
        if len(self._pending) >= self.max_pending:
            self.overflow_count += 1
            return EnqueueResult(
                accepted=False,
                job=None,
                position=len(self._pending),
                overflow=True,
                message=f"Question queue full ({self.max_pending} waiting). Clear queue or wait for current answer.",
            )

        ts_ms = int(time.time() * 1000) if now_ms is None else now_ms
        job = QuestionJob(
            question_id=f"q_{uuid.uuid4().hex[:8]}",
            question_text=question_text.strip(),
            created_at_ms=ts_ms,
            transcript_snapshot=list(transcript_snapshot or []),
            stt_ms=stt_ms,
            eos_wait_ms=eos_wait_ms,
        )
        self._pending.append(job)
        return EnqueueResult(
            accepted=True,
            job=job,
            position=len(self._pending),
            overflow=False,
            message="Queued",
        )

    def start_next(self, now_ms: int | None = None) -> QuestionJob | None:
        """
        If no job is currently active and there are pending jobs, pops the oldest pending job
        (FIFO) and marks it active.
        """
        if self.active_job is not None:
            return None
        if not self._pending:
            return None

        job = self._pending.popleft()
        job.started_at_ms = int(time.time() * 1000) if now_ms is None else now_ms
        self.active_job = job
        return job

    def finish_active(self, question_id: str | None = None, now_ms: int | None = None) -> QuestionJob | None:
        """
        Marks the active job as finished (if it matches `question_id` and wasn't cancelled)
        and frees the slot for the next FIFO job.
        """
        if self.active_job is None:
            return None
        if question_id is not None and self.active_job.question_id != question_id:
            return None

        finished = self.active_job
        finished.completed_at_ms = int(time.time() * 1000) if now_ms is None else now_ms
        if not finished.cancelled:
            self.completed_count += 1
        self.active_job = None
        return finished

    def clear_pending(self) -> int:
        """Clears waiting questions without cancelling the currently generating answer."""
        cleared = len(self._pending)
        self._pending.clear()
        return cleared

    def cancel_all(self) -> int:
        """
        Called on Stop: clears all pending jobs AND marks the active job as cancelled
        so an in-flight LLM generation is discarded and never emitted to the overlay.
        """
        cleared = len(self._pending)
        self._pending.clear()
        if self.active_job is not None:
            self.active_job.cancelled = True
            self.active_job = None
            cleared += 1
        return cleared
