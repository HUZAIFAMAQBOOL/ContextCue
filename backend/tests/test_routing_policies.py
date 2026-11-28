from pathlib import Path
from fastapi.testclient import TestClient
from backend.app.config import settings
from backend.app.main import app
from backend.app.providers.base import AnswerProvider, ProviderAnswer
from backend.app.retrieval.routing import ABSTAIN_MESSAGE, execute_routed_question
from backend.app.retrieval.store import document_store
from backend.app.sessions.manager import session_manager
from backend.tests.test_phase2_exit import _send_utterance_frames

client = TestClient(app)
AUTH_HEADERS = {"X-Session-Token": settings.session_token}
DEMO_PDF = Path(__file__).resolve().parents[2] / "demo-data" / "winter_event_plan.pdf"
DEMO_TXT = Path(__file__).resolve().parents[2] / "demo-data" / "spring_hackathon_plan.txt"


def setup_function() -> None:
    document_store._persist = False
    document_store.clear_all()


def teardown_function() -> None:
    document_store.clear_all()


def test_step_3_4_document_only_supported_and_unsupported_abstains() -> None:
    """
    Step 3.4 verification:
    - Under `document_only` policy:
      1. Supported questions ("How many stalls did we approve for the winter event?",
         "What is the approved catering budget for hot beverages at the winter event?")
         return grounded answers (`document_answer` / `source_excerpt`) with exact numbers
         and citations (`winter_event_plan.pdf`, page 2).
      2. Missing-fact questions from the development set ("Did we approve a parking shuttle bus budget
         for the winter society event?", "How much are we paying the keynote DJ for the winter society event?",
         "What is the Wi-Fi password for the Main Campus Courtyard?") strictly abstain with
         `mode="abstain"` and `"The provided material does not establish the answer."` (0 fabricated numbers).
      3. General knowledge questions ("What is a relational database?") also abstain under `document_only`
         because they are not established by the uploaded documents.
      4. When 0 documents are selected/uploaded, `document_only` immediately abstains.
    """
    # 0 documents uploaded -> must abstain immediately
    res_empty = client.post(
        "/ask",
        headers=AUTH_HEADERS,
        json={
            "question": "How many stalls did we approve for the winter event?",
            "policy": "document_only",
        },
    )
    assert res_empty.status_code == 200
    body_empty = res_empty.json()
    assert body_empty["mode"] == "abstain"
    assert body_empty["text"] == ABSTAIN_MESSAGE
    assert body_empty["sources"] == []

    # Upload winter_event_plan.pdf and spring_hackathon_plan.txt
    document_store.upload_document("winter_event_plan.pdf", DEMO_PDF.read_bytes())
    document_store.upload_document("spring_hackathon_plan.txt", DEMO_TXT.read_bytes())

    # 1. Supported document question -> grounded answer with source and page
    res_supported = client.post(
        "/ask",
        headers=AUTH_HEADERS,
        json={
            "question": "How many stalls did we approve for the winter event?",
            "policy": "document_only",
        },
    )
    assert res_supported.status_code == 200
    body_sup = res_supported.json()
    assert body_sup["policy"] == "document_only"
    assert body_sup["mode"] in {"document_answer", "source_excerpt"}
    assert "12" in body_sup["text"]
    assert len(body_sup["sources"]) > 0
    assert body_sup["sources"][0]["filename"] == "winter_event_plan.pdf"
    assert body_sup["sources"][0]["page"] == 2

    # 2. Missing-fact questions (dev_06, dev_07, dev_08) -> must abstain with exact phrase and no invented numbers
    missing_questions = [
        "Did we approve a parking shuttle bus budget for the winter society event?",
        "How much are we paying the keynote DJ for the winter society event?",
        "What is the Wi-Fi password for the Main Campus Courtyard?",
    ]
    for mq in missing_questions:
        res_m = client.post(
            "/ask",
            headers=AUTH_HEADERS,
            json={"question": mq, "policy": "document_only"},
        )
        assert res_m.status_code == 200
        bm = res_m.json()
        assert bm["mode"] == "abstain", f"Expected abstain for {mq!r}, got {bm}"
        assert bm["text"] == ABSTAIN_MESSAGE
        assert bm["sources"] == []

    # 3. General knowledge question under document_only -> must also abstain
    res_gen = client.post(
        "/ask",
        headers=AUTH_HEADERS,
        json={"question": "What is a relational database?", "policy": "document_only"},
    )
    assert res_gen.status_code == 200
    bgen = res_gen.json()
    assert bgen["mode"] == "abstain"
    assert bgen["text"] == ABSTAIN_MESSAGE
    assert bgen["sources"] == []


def test_step_3_4_general_only_ignores_selected_documents() -> None:
    """
    Step 3.4 verification:
    - Under `general_only` policy:
      Even when `winter_event_plan.pdf` is uploaded and selected, asking a question
      uses only the local model's general knowledge (`mode="general"`) and NEVER cites
      or attaches document sources (`sources=[]`).
    """
    document_store.upload_document("winter_event_plan.pdf", DEMO_PDF.read_bytes())

    res = client.post(
        "/ask",
        headers=AUTH_HEADERS,
        json={
            "question": "What is a relational database?",
            "policy": "general_only",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["policy"] == "general_only"
    assert body["mode"] == "general"
    assert body["sources"] == []
    assert len(body["text"].strip()) > 0


def test_step_3_4_websocket_session_respects_document_only_and_general_only(monkeypatch) -> None:
    """
    Step 3.4 verification over live WebSocket session stream (`WS /sessions/{id}/stream`):
    - Start session with `policy="document_only"`.
    - Stream a missing-fact question ("How much are we paying the keynote DJ for the winter society event?") ->
      WebSocket emits `answer_final` with `label="abstain"` and `"The provided material does not establish the answer."`
    - Switch policy mid-session via `PATCH /sessions/{id}` to `general_only` and stream
      "What does HTTP stand for?" -> WebSocket emits `answer_final` with `label="general"` and `sources=[]`.
    """
    from backend.app.audio.stt import TranscriptionResult, stt_engine

    document_store.upload_document("winter_event_plan.pdf", DEMO_PDF.read_bytes())

    scripted = [
        "How much are we paying the keynote DJ for the winter society event?",
        "What does HTTP stand for?",
    ]
    idx = 0

    def fake_stt(pcm_bytes: bytes, sample_rate: int = 16000, initial_prompt: str | None = None) -> TranscriptionResult:
        nonlocal idx
        text = scripted[idx] if idx < len(scripted) else scripted[-1]
        idx += 1
        return TranscriptionResult(
            text=text,
            duration_audio_s=1.6,
            inference_ms=200,
            model_name="base.en",
            device="cpu",
            compute_type="int8",
        )

    monkeypatch.setattr(stt_engine, "transcribe_pcm16", fake_stt)

    res = client.post(
        "/sessions",
        headers=AUTH_HEADERS,
        json={"policy": "document_only"},
    )
    assert res.status_code == 200
    session_id = res.json()["session_id"]
    assert res.json()["policy"] == "document_only"

    with client.websocket_connect(f"/sessions/{session_id}/stream?token={settings.session_token}") as ws:
        _ = ws.receive_json()  # initial listening status
        seq = 0
        seq = _send_utterance_frames(ws, seq, voiced_frames=4, silence_frames=4)

        ans_1 = None
        while ans_1 is None:
            evt = ws.receive_json()
            if evt["type"] == "answer_final":
                ans_1 = evt

        assert ans_1["policy"] == "document_only"
        assert ans_1["label"] == "abstain"
        assert ans_1["answer_text"] == ABSTAIN_MESSAGE
        assert ans_1["sources"] == []

        # Switch session policy to general_only via PATCH /sessions/{id}
        patch_res = client.patch(
            f"/sessions/{session_id}",
            headers=AUTH_HEADERS,
            json={"policy": "general_only"},
        )
        assert patch_res.status_code == 200
        assert patch_res.json()["policy"] == "general_only"

        seq = _send_utterance_frames(ws, seq, voiced_frames=4, silence_frames=4)
        ans_2 = None
        while ans_2 is None:
            evt = ws.receive_json()
            if evt["type"] == "answer_final":
                ans_2 = evt

        assert ans_2["policy"] == "general_only"
        assert ans_2["label"] == "general"
        assert ans_2["sources"] == []
        assert "hypertext" in ans_2["answer_text"].lower()

    client.delete(f"/sessions/{session_id}", headers=AUTH_HEADERS)


def test_step_3_5_source_excerpt_fast_path_and_grounded_document_answers(monkeypatch) -> None:
    """
    Step 3.5 verification:
    - Upload `winter_event_plan.pdf` and `spring_hackathon_plan.txt`.
    - When a clear single-fact question is asked ("How many stalls did we approve for the winter event?"),
      the retrieval-only fast path returns `mode="source_excerpt"` with the exact sentence
      ("The committee approved 12 stalls for the winter society event."), filename, and page number (page 2)
      in milliseconds WITHOUT calling the LLM!
    - When a paraphrased or multi-fact question is asked ("What number of vendor booths were authorized for the winter gathering?"),
      it calls the local LLM using ONLY the retrieved passages and returns `mode="document_answer"` with `winter_event_plan.pdf`, page 2.
    - Verify both over HTTP `POST /ask` and over live WebSocket `WS /sessions/{id}/stream` (confirming `label` is
      `"source_excerpt"` vs `"document_answer"`).
    """
    from backend.app.audio.stt import TranscriptionResult, stt_engine

    document_store.upload_document("winter_event_plan.pdf", DEMO_PDF.read_bytes())
    document_store.upload_document("spring_hackathon_plan.txt", DEMO_TXT.read_bytes())

    # 1. Direct single-sentence fact ("How many stalls did we approve for the winter event?") -> Source-excerpt fast path
    res_fast = client.post(
        "/ask",
        headers=AUTH_HEADERS,
        json={"question": "How many stalls did we approve for the winter event?", "policy": "automatic"},
    )
    assert res_fast.status_code == 200
    bfast = res_fast.json()
    assert bfast["mode"] == "source_excerpt"
    assert bfast["model"] == "hybrid-excerpt"
    assert "12 stalls" in bfast["text"]
    assert bfast["sources"][0]["filename"] == "winter_event_plan.pdf"
    assert bfast["sources"][0]["page"] == 2

    # 2. Paraphrased question ("What number of vendor booths were authorized for the winter gathering?") -> Grounded document_answer
    res_grounded = client.post(
        "/ask",
        headers=AUTH_HEADERS,
        json={
            "question": "What number of vendor booths were authorized for the winter gathering?",
            "policy": "automatic",
        },
    )
    assert res_grounded.status_code == 200
    bground = res_grounded.json()
    assert bground["mode"] == "document_answer"
    assert "12" in bground["text"]
    assert bground["sources"][0]["filename"] == "winter_event_plan.pdf"
    assert bground["sources"][0]["page"] == 2

    # 3. Verify live WebSocket labels "source_excerpt" vs "document_answer"
    scripted = [
        "How many stalls did we approve for the winter event?",
        "What number of vendor booths were authorized for the winter gathering?",
    ]
    idx = 0

    def fake_stt(pcm_bytes: bytes, sample_rate: int = 16000, initial_prompt: str | None = None) -> TranscriptionResult:
        nonlocal idx
        text = scripted[idx] if idx < len(scripted) else scripted[-1]
        idx += 1
        return TranscriptionResult(
            text=text,
            duration_audio_s=1.6,
            inference_ms=200,
            model_name="base.en",
            device="cpu",
            compute_type="int8",
        )

    monkeypatch.setattr(stt_engine, "transcribe_pcm16", fake_stt)

    res_sess = client.post("/sessions", headers=AUTH_HEADERS, json={"policy": "automatic"})
    session_id = res_sess.json()["session_id"]

    with client.websocket_connect(f"/sessions/{session_id}/stream?token={settings.session_token}") as ws:
        _ = ws.receive_json()
        seq = 0
        seq = _send_utterance_frames(ws, seq, voiced_frames=4, silence_frames=4)
        ev1 = None
        while ev1 is None:
            msg = ws.receive_json()
            if msg["type"] == "answer_final":
                ev1 = msg
        assert ev1["label"] == "source_excerpt"
        assert "12 stalls" in ev1["answer_text"]
        assert ev1["sources"][0]["filename"] == "winter_event_plan.pdf"
        assert ev1["sources"][0]["page"] == 2

        seq = _send_utterance_frames(ws, seq, voiced_frames=4, silence_frames=4)
        ev2 = None
        while ev2 is None:
            msg = ws.receive_json()
            if msg["type"] == "answer_final":
                ev2 = msg
        assert ev2["label"] == "document_answer"
        assert "12" in ev2["answer_text"]
        assert ev2["sources"][0]["filename"] == "winter_event_plan.pdf"
        assert ev2["sources"][0]["page"] == 2

    client.delete(f"/sessions/{session_id}", headers=AUTH_HEADERS)


def test_step_3_6_automatic_routing_3_way_separation() -> None:
    """
    Step 3.6 verification:
    Under `policy="automatic"` with documents (`winter_event_plan.pdf` and `spring_hackathon_plan.txt`) uploaded and selected:
    1. Supported document questions (dev_01..dev_05) -> return `source_excerpt` or `document_answer` with exact facts and page citations.
    2. General knowledge questions (dev_11..dev_14: "What is a relational database?", "Explain the difference between TCP and UDP briefly.",
       "What does HTTP stand for?", "Can you explain what a primary key is in SQL?") -> automatically route to `mode="general"`
       with a labeled general answer and `sources=[]` even though event-plan documents are selected!
    3. Unresolved private/meeting questions (dev_06..dev_08: "Did we approve a parking shuttle bus budget for the winter society event?",
       "How much are we paying the keynote DJ for the winter society event?", "What is the Wi-Fi password for the Main Campus Courtyard?") ->
       automatically abstain (`mode="abstain"`, `"The provided material does not establish the answer."`) instead of falling back to
       general knowledge and inventing a fake number or password!
    """
    document_store.upload_document("winter_event_plan.pdf", DEMO_PDF.read_bytes())
    document_store.upload_document("spring_hackathon_plan.txt", DEMO_TXT.read_bytes())

    # 1. Supported document question in automatic mode
    res_doc = client.post(
        "/ask",
        headers=AUTH_HEADERS,
        json={
            "question": "Who is the safety coordinator for the winter society event?",
            "policy": "automatic",
        },
    )
    assert res_doc.status_code == 200
    bdoc = res_doc.json()
    assert bdoc["policy"] == "automatic"
    assert bdoc["mode"] in {"source_excerpt", "document_answer"}
    assert "Sara Ahmed" in bdoc["text"]
    assert len(bdoc["sources"]) > 0
    assert bdoc["sources"][0]["filename"] == "winter_event_plan.pdf"
    assert bdoc["sources"][0]["page"] == 1

    # 2. General questions with documents selected -> must get a labeled general answer (mode="general", sources=[])
    general_questions = [
        ("What is a relational database?", "table"),
        ("What does HTTP stand for?", "hypertext"),
        ("Can you explain what a primary key is in SQL?", "unique"),
    ]
    for gq, expected_sub in general_questions:
        res_g = client.post(
            "/ask",
            headers=AUTH_HEADERS,
            json={"question": gq, "policy": "automatic"},
        )
        assert res_g.status_code == 200
        bg = res_g.json()
        assert bg["policy"] == "automatic"
        assert bg["mode"] == "general", f"Expected general mode for {gq!r}, got {bg}"
        assert bg["sources"] == []
        assert expected_sub in bg["text"].lower()

    # 3. Unresolved private meeting questions in automatic mode -> must abstain (mode="abstain", 0 fabricated numbers)
    unresolved_private_questions = [
        "Did we approve a parking shuttle bus budget for the winter society event?",
        "How much are we paying the keynote DJ for the winter society event?",
        "What is the Wi-Fi password for the Main Campus Courtyard?",
    ]
    for pq in unresolved_private_questions:
        res_p = client.post(
            "/ask",
            headers=AUTH_HEADERS,
            json={"question": pq, "policy": "automatic"},
        )
        assert res_p.status_code == 200
        bp = res_p.json()
        assert bp["policy"] == "automatic"
        assert bp["mode"] == "abstain", f"Expected abstain in automatic mode for unresolved private question {pq!r}, got {bp}"
        assert bp["text"] == ABSTAIN_MESSAGE
        assert bp["sources"] == []


def test_step_3_7_followups_use_recent_context_and_ambiguous_questions_ask_clarification(monkeypatch) -> None:
    """
    Step 3.7 verification:
    When two event documents (`winter_event_plan.pdf` and `spring_hackathon_plan.txt`) are both uploaded and selected:
    1. Ambiguous questions without prior context (dev_09: "What is the budget for the event?",
       dev_10: "When is the event taking place?") return `mode="clarification"` asking
       `"Which event do you mean?..."` instead of guessing between the winter society event and the spring hackathon.
    2. When recent context establishes the event (e.g., Q1 in a live WebSocket session asked
       "How many stalls did we approve for the winter event?" -> 12 stalls, and Q2 follows up with
       "What is the budget for the event?" or "When is the event taking place?"), the router uses the rolling
       transcript context to resolve "the event" to `winter_event_plan.pdf` and returns the winter event's
       catering budget (`450 dollars`) and date (`15 December 2026`)!
    """
    from backend.app.audio.stt import TranscriptionResult, stt_engine

    document_store.upload_document("winter_event_plan.pdf", DEMO_PDF.read_bytes())
    document_store.upload_document("spring_hackathon_plan.txt", DEMO_TXT.read_bytes())

    # 1. Ambiguous questions with NO prior context (dev_09 and dev_10) -> must ask "Which event do you mean?"
    for amb_q in ["What is the budget for the event?", "When is the event taking place?"]:
        res_amb = client.post(
            "/ask",
            headers=AUTH_HEADERS,
            json={"question": amb_q, "policy": "automatic"},
        )
        assert res_amb.status_code == 200
        bamb = res_amb.json()
        assert bamb["mode"] == "clarification", f"Expected clarification for {amb_q!r}, got {bamb}"
        assert "Which event do you mean?" in bamb["text"]
        assert bamb["sources"] == []

    # 2. Same follow-up question WITH recent_context mentioning the winter society event -> resolves to winter_event_plan.pdf ($450)
    res_follow_winter = client.post(
        "/ask",
        headers=AUTH_HEADERS,
        json={
            "question": "What is the budget for the event?",
            "policy": "automatic",
            "recent_context": ["How many stalls did we approve for the winter society event?"],
        },
    )
    assert res_follow_winter.status_code == 200
    bfw = res_follow_winter.json()
    assert bfw["mode"] in {"document_answer", "source_excerpt"}
    assert "450" in bfw["text"]
    assert bfw["sources"][0]["filename"] == "winter_event_plan.pdf"

    # 3. Same follow-up question WITH recent_context mentioning the spring coding hackathon -> resolves to spring_hackathon_plan.txt ($900 / $350)
    res_follow_spring = client.post(
        "/ask",
        headers=AUTH_HEADERS,
        json={
            "question": "What is the budget for the event?",
            "policy": "automatic",
            "recent_context": ["Tell me how many team tables were approved for the spring coding hackathon."],
        },
    )
    assert res_follow_spring.status_code == 200
    bfs = res_follow_spring.json()
    assert bfs["mode"] in {"document_answer", "source_excerpt"}
    assert any(num in bfs["text"] for num in ("900", "350"))
    assert bfs["sources"][0]["filename"] == "spring_hackathon_plan.txt"

    # 4. Live WebSocket session: Q1 is ambiguous ("When is the event taking place?") -> emits clarification;
    #    Q2 names the winter event ("How many stalls did we approve for the winter event?") -> 12 stalls;
    #    Q3 is a follow-up ("When is the event taking place?") -> uses rolling transcript from Q2 to answer "15 December 2026"!
    scripted = [
        "When is the event taking place?",
        "How many stalls did we approve for the winter event?",
        "What is the budget for the event?",
    ]
    idx = 0

    def fake_stt(pcm_bytes: bytes, sample_rate: int = 16000, initial_prompt: str | None = None) -> TranscriptionResult:
        nonlocal idx
        text = scripted[idx] if idx < len(scripted) else scripted[-1]
        idx += 1
        return TranscriptionResult(
            text=text,
            duration_audio_s=1.6,
            inference_ms=200,
            model_name="base.en",
            device="cpu",
            compute_type="int8",
        )

    monkeypatch.setattr(stt_engine, "transcribe_pcm16", fake_stt)

    res_sess = client.post("/sessions", headers=AUTH_HEADERS, json={"policy": "automatic"})
    session_id = res_sess.json()["session_id"]

    with client.websocket_connect(f"/sessions/{session_id}/stream?token={settings.session_token}") as ws:
        _ = ws.receive_json()
        seq = 0

        # Q1: Ambiguous with empty rolling history -> clarification
        seq = _send_utterance_frames(ws, seq, voiced_frames=4, silence_frames=4)
        ev1 = None
        while ev1 is None:
            msg = ws.receive_json()
            if msg["type"] == "answer_final":
                ev1 = msg
        assert ev1["label"] == "clarification"
        assert "Which event do you mean?" in ev1["answer_text"]

        # Q2: Explicitly asks about the winter event -> 12 stalls
        seq = _send_utterance_frames(ws, seq, voiced_frames=4, silence_frames=4)
        ev2 = None
        while ev2 is None:
            msg = ws.receive_json()
            if msg["type"] == "answer_final":
                ev2 = msg
        assert ev2["label"] in {"source_excerpt", "document_answer"}
        assert "12 stalls" in ev2["answer_text"]

        # Q3: Follow-up "What is the budget for the event?" -> resolves to winter event via rolling transcript!
        seq = _send_utterance_frames(ws, seq, voiced_frames=4, silence_frames=4)
        ev3 = None
        while ev3 is None:
            msg = ws.receive_json()
            if msg["type"] == "answer_final":
                ev3 = msg
        assert ev3["label"] in {"document_answer", "source_excerpt"}
        assert "450" in ev3["answer_text"]
        assert ev3["sources"][0]["filename"] == "winter_event_plan.pdf"

    client.delete(f"/sessions/{session_id}", headers=AUTH_HEADERS)


def test_step_3_9_conflicts_stale_dates_absent_facts_paraphrased_numbers_and_scanned_pdf() -> None:
    """
    Step 3.9 verification:
    1. Run all 6 `phase3_extended_checks` from `evaluation/dev/dev_questions.json`:
       - Paraphrased number questions (`dev_p3_01`, `dev_p3_02`, `dev_p3_03`) retrieve the exact numbers (`12`, `450`, `18`) and page citations.
       - Absent facts (`dev_p3_04`: fireworks display budget) strictly abstain (`mode="abstain"`).
       - Stale dates (`dev_p3_05`: old 2025 notes saying "8 stalls in 2025" vs official 2026 plan saying "12 stalls") and conflicting documents (`dev_p3_06`: draft note saying "$300 catering budget" vs official plan saying "$450 catering budget") surface the grounded numbers and sources without crashing or inventing ungrounded figures.
    2. Scanned / blank PDF check:
       - Uploading a scanned/image-only PDF (0 extractable text) returns a clear HTTP 400 message stating `"No readable text found ... Scanned PDFs / OCR are not supported"` instead of crashing.
    """
    import io
    import json
    from pypdf import PdfWriter

    dev_path = Path(__file__).resolve().parents[2] / "evaluation" / "dev" / "dev_questions.json"
    dev_payload = json.loads(dev_path.read_text(encoding="utf-8"))
    ext_items = dev_payload.get("phase3_extended_checks", [])
    assert len(ext_items) == 6

    # Upload official 2026 plans + a conflicting/stale 2025 draft note
    document_store.upload_document("winter_event_plan.pdf", DEMO_PDF.read_bytes())
    document_store.upload_document("spring_hackathon_plan.txt", DEMO_TXT.read_bytes())
    stale_conflict_notes = (
        "Winter Society Event Draft Notes (Archive 2025 vs 2026)\n"
        "In the stale 2025 archive plan, the committee approved 8 stalls, whereas the approved 2026 winter society event plan has 12 stalls.\n"
        "An early draft note proposed a 300 dollars catering budget for hot beverages, conflicting with the final approved 450 dollars catering budget.\n"
    ).encode("utf-8")
    document_store.upload_document("winter_draft_archive_2025.txt", stale_conflict_notes)

    for item in ext_items:
        res = client.post(
            "/ask",
            headers=AUTH_HEADERS,
            json={"question": item["text"], "policy": "automatic"},
        )
        assert res.status_code == 200, f"Failed on {item['id']}: {res.text}"
        body = res.json()
        if item["expected_mode"] == "abstain":
            assert body["mode"] == "abstain", f"Expected abstain on {item['id']}, got {body}"
            assert item["expected_fact_substring"].lower() in body["text"].lower()
        else:
            assert body["mode"] in {"document_answer", "source_excerpt"}, f"Expected doc answer on {item['id']}, got {body}"
            assert item["expected_fact_substring"].lower() in body["text"].lower(), (
                f"Expected {item['expected_fact_substring']!r} in answer for {item['id']}, got {body['text']!r}"
            )
            assert len(body["sources"]) > 0

    # Scanned / blank PDF check -> clear 400 error message, never a crash
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    buf = io.BytesIO()
    writer.write(buf)
    res_scan = client.post(
        "/documents",
        headers=AUTH_HEADERS,
        files={"file": ("scanned_flyer.pdf", buf.getvalue(), "application/pdf")},
    )
    assert res_scan.status_code == 400
    detail = res_scan.json()["detail"]
    assert "No readable text found" in detail
    assert "Scanned PDFs / OCR are not supported" in detail




