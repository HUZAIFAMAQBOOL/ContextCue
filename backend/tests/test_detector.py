import json
from pathlib import Path
from backend.app.detection.detector import QuestionDetector

DEV_SET_PATH = Path(__file__).resolve().parents[2] / "evaluation" / "dev" / "dev_questions.json"


def test_question_detector_covers_core_patterns() -> None:
    detector = QuestionDetector()

    # Must detect questions & requests (even without trailing '?' as often happens in live STT)
    positives = [
        "How many stalls did we approve for the winter event?",
        "how many stalls did we approve for the winter event",
        "Did we approve a parking shuttle bus budget for the winter society event?",
        "did we decide on the catering budget yet",
        "Tell me how many team tables were approved for the spring coding hackathon.",
        "Explain the difference between TCP and UDP briefly.",
        "Can you explain what a primary key is in SQL?",
        "What is a relational database?",
        "Okay, so what time do doors open to visitors?",
        "I have been with our FFX equal 39. What does HTTP stand for? Option of XN.",
    ]
    for text in positives:
        res = detector.detect(text)
        assert res.is_question_or_request is True, f"Expected True for {text!r}, got {res}"

    # Must ignore declarative statements, agenda transitions, and name-only mentions
    negatives = [
        "We decided 12 stalls for the winter society event yesterday.",
        "Sara Ahmed confirmed she will arrive at nine in the morning.",
        "I think the catering budget of 450 dollars looks reasonable.",
        "Hey Ali, thanks for joining the call.",
        "Hey Ali",
        "Okay thanks",
        "Let us move on to the next slide on the agenda.",
        "The audio quality on this call is very clear today.",
    ]
    for text in negatives:
        res = detector.detect(text)
        assert res.is_question_or_request is False, f"Expected False for {text!r}, got {res}"


def test_question_detector_on_20_item_development_set() -> None:
    """
    Step 2.3 verification: Run the detector against all 20 items in evaluation/dev/dev_questions.json,
    compute precision, recall, and list any failures. Target is >= 80% precision and recall.
    """
    assert DEV_SET_PATH.exists(), f"Missing development set at {DEV_SET_PATH}"
    payload = json.loads(DEV_SET_PATH.read_text(encoding="utf-8"))
    items = payload["items"]
    assert len(items) == 20

    detector = QuestionDetector()
    tp = fp = tn = fn = 0
    failures: list[str] = []

    for item in items:
        expected = bool(item["is_question_or_request"])
        res = detector.detect(item["text"])
        actual = res.is_question_or_request

        if expected and actual:
            tp += 1
        elif not expected and not actual:
            tn += 1
        elif not expected and actual:
            fp += 1
            failures.append(f"FP {item['id']}: {item['text']!r} (reason={res.reason})")
        else:
            fn += 1
            failures.append(f"FN {item['id']}: {item['text']!r} (reason={res.reason})")

        # Also test without trailing punctuation to simulate raw Whisper output
        raw_no_punct = item["text"].rstrip("?.!")
        res_no_punct = detector.detect(raw_no_punct)
        assert res_no_punct.is_question_or_request == expected, (
            f"Punctuation-stripped mismatch on {item['id']}: {raw_no_punct!r}"
        )

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0

    print(
        f"\n[Step 2.3 Dev Set Evaluation] n=20 | TP={tp} TN={tn} FP={fp} FN={fn} | "
        f"Precision={precision:.1%} Recall={recall:.1%} | Failures={failures}"
    )

    assert precision >= 0.80, f"Precision {precision:.1%} below 80% target; failures={failures}"
    assert recall >= 0.80, f"Recall {recall:.1%} below 80% target; failures={failures}"
    assert len(failures) == 0, f"Unexpected failures on 20-item dev set: {failures}"
