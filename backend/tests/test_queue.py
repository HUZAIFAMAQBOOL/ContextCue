from backend.app.detection.queue import QuestionQueue


def test_fifo_order_and_single_active_job() -> None:
    """
    Step 2.4 verification: Two questions asked quickly are dequeued and answered in strict FIFO order,
    with unique IDs, timestamps, wait_ms, and transcript snapshots preserved.
    """
    q = QuestionQueue(max_pending=5)

    res1 = q.enqueue(
        "What is a relational database?",
        transcript_snapshot=["Welcome everyone", "What is a relational database?"],
        now_ms=1000,
    )
    res2 = q.enqueue(
        "What does HTTP stand for?",
        transcript_snapshot=["Welcome everyone", "What is a relational database?", "What does HTTP stand for?"],
        now_ms=1200,
    )

    assert res1.accepted is True and res1.position == 1
    assert res2.accepted is True and res2.position == 2
    assert res1.job is not None and res2.job is not None
    assert res1.job.question_id != res2.job.question_id

    # Start first job at t=1500ms
    active1 = q.start_next(now_ms=1500)
    assert active1 is not None
    assert active1.question_id == res1.job.question_id
    assert active1.question_text == "What is a relational database?"
    assert active1.wait_ms() == 500
    assert active1.transcript_snapshot == ["Welcome everyone", "What is a relational database?"]

    # While active1 is running, start_next() must return None (only 1 active job allowed)
    assert q.start_next(now_ms=1600) is None
    assert q.pending_count == 1

    # Finish active1 at t=2500ms -> now job 2 can start
    finished1 = q.finish_active(active1.question_id, now_ms=2500)
    assert finished1 is not None
    assert q.completed_count == 1

    active2 = q.start_next(now_ms=2550)
    assert active2 is not None
    assert active2.question_id == res2.job.question_id
    assert active2.question_text == "What does HTTP stand for?"
    assert active2.wait_ms() == 1350  # 2550 - 1200


def test_queue_limit_5_and_visible_overflow() -> None:
    """
    Step 2.4 verification: Pending queue accepts up to 5 waiting jobs; the 6th waiting job
    is rejected with overflow=True and a clear warning message.
    """
    q = QuestionQueue(max_pending=5)
    for i in range(1, 6):
        res = q.enqueue(f"Question {i}?", now_ms=1000 + i * 100)
        assert res.accepted is True
        assert res.overflow is False
        assert res.position == i

    # 6th waiting item overflows
    overflow_res = q.enqueue("Question 6?", now_ms=2000)
    assert overflow_res.accepted is False
    assert overflow_res.overflow is True
    assert "Question queue full (5 waiting)" in overflow_res.message
    assert q.overflow_count == 1


def test_cancel_all_on_stop_cancels_active_and_clears_pending() -> None:
    """
    Step 2.4 verification: Calling cancel_all() on Stop marks the active job as cancelled
    and clears all waiting jobs so late answers never leak out.
    """
    q = QuestionQueue(max_pending=5)
    r1 = q.enqueue("Question 1?", now_ms=1000)
    r2 = q.enqueue("Question 2?", now_ms=1100)
    assert r1.job is not None and r2.job is not None

    active = q.start_next(now_ms=1200)
    assert active is not None

    cancelled_total = q.cancel_all()
    assert cancelled_total == 2
    assert active.cancelled is True
    assert q.active_job is None
    assert q.pending_count == 0
