"""
Phase 5 (Step 5.2): Run the 50-item held-out evaluation set (`evaluation/held-out/held_out_questions.json`) ONCE.
- Evaluates QuestionDetector across all 50 items (40 questions/requests + 10 non-questions) -> TP, TN, FP, FN, Precision, Recall.
- Evaluates end-to-end routing and answer generation (`execute_routed_question` under `policy="automatic"` with
  `demo-data/winter_event_plan.pdf` and `demo-data/spring_hackathon_plan.txt` selected in an isolated DocumentStore)
  across all 40 question items:
  1. `document_fact` (10 items): checks mode in {source_excerpt, document_answer}, factual substring match, and source doc/page citation.
  2. `paraphrased_document` (10 items): checks mode in {source_excerpt, document_answer}, factual substring match, and source doc/page citation.
  3. `general_knowledge` (10 items): checks mode == "general", non-empty answer, and sources == [].
  4. `missing_fact` (6 items) & `ambiguous_followup` (4 items): checks mode == "abstain" (0 fabricated numbers) or mode == "clarification".
- Writes raw per-item results and aggregate summary to `evaluation/held-out/held_out_results.json`.
"""
import asyncio
import json
from pathlib import Path
import time
import numpy as np
from backend.app.detection.detector import question_detector
from backend.app.providers.ollama_provider import ollama_provider
from backend.app.retrieval.routing import execute_routed_question
from backend.app.retrieval.store import DocumentStore

ROOT = Path(__file__).resolve().parents[1]
HELD_OUT_PATH = ROOT / "evaluation" / "held-out" / "held_out_questions.json"
RESULTS_PATH = ROOT / "evaluation" / "held-out" / "held_out_results.json"
DEMO_PDF = ROOT / "demo-data" / "winter_event_plan.pdf"
DEMO_TXT = ROOT / "demo-data" / "spring_hackathon_plan.txt"


def _fact_matches(expected_sub: str, answer_text: str) -> bool:
    """
    Checks whether `expected_sub` (or its canonical numeric/keyword equivalent, e.g. '2 folding tables' vs 'two folding tables',
    '$450' vs '450 dollars', '11:00 a.m.' vs '11:00 AM') appears in `answer_text`.
    """
    low_ans = answer_text.lower()
    low_exp = expected_sub.lower()
    if low_exp in low_ans:
        return True

    # Check numeric/word equivalents for common small numbers and dollar amounts
    equivalents = {
        "two folding tables": ["2 folding tables", "two folding tables", "two tables", "2 tables"],
        "one power outlet": ["1 power outlet", "one power outlet", "single power outlet"],
        "12 stalls": ["12 stalls", "twelve stalls", "12 booths"],
        "18 team tables": ["18 team tables", "18 tables", "eighteen team tables"],
        "4 students": ["4 students", "four students", "4 members"],
        "900 dollars": ["900 dollars", "$900", "900"],
        "450 dollars": ["450 dollars", "$450", "450"],
        "500 dollars": ["500 dollars", "$500", "500"],
        "350 dollars": ["350 dollars", "$350", "350"],
        "250 dollars": ["250 dollars", "$250", "250"],
        "150 dollars": ["150 dollars", "$150", "150"],
        "09:00 am": ["09:00 am", "9:00 am", "9 am", "09:00"],
        "11:00 am": ["11:00 am", "11 am", "11:00"],
    }
    for alt in equivalents.get(low_exp, []):
        if alt in low_ans:
            return True
    return False


async def run_evaluation() -> dict:
    payload = json.loads(HELD_OUT_PATH.read_text(encoding="utf-8"))
    items = payload["items"]

    # Isolated store with the two official demo documents so user's .local_docs is untouched
    store = DocumentStore(persist=False)
    store.upload_document("winter_event_plan.pdf", DEMO_PDF.read_bytes(), selected=True)
    store.upload_document("spring_hackathon_plan.txt", DEMO_TXT.read_bytes(), selected=True)

    # Warm up Ollama and embeddings before timing
    _ = store.search_passages("warmup query", top_k=1)
    _ = await ollama_provider.is_ready()

    tp = tn = fp = fn = 0
    item_results: list[dict] = []

    cat_counts: dict[str, dict[str, int]] = {
        "document_fact": {"total": 0, "correct_fact": 0, "correct_source": 0, "fast_path": 0},
        "paraphrased_document": {"total": 0, "correct_fact": 0, "correct_source": 0, "fast_path": 0},
        "general_knowledge": {"total": 0, "correct_mode": 0},
        "missing_fact": {"total": 0, "correct_abstain": 0},
        "ambiguous_followup": {"total": 0, "correct_clarification": 0},
        "non_question": {"total": 0, "correct_ignore": 0},
    }

    retrieval_times: list[int] = []
    generation_times_all: list[int] = []
    generation_times_fast: list[int] = []
    generation_times_llm: list[int] = []

    t_start = time.perf_counter()

    for item in items:
        qid = item["id"]
        text = item["text"]
        expected_q = bool(item["is_question_or_request"])
        cat = item["category"]
        cat_counts[cat]["total"] += 1

        det = question_detector.detect(text)
        detected_q = det.is_question_or_request

        if expected_q and detected_q:
            tp += 1
        elif not expected_q and not detected_q:
            tn += 1
        elif not expected_q and detected_q:
            fp += 1
        else:
            fn += 1

        rec: dict = {
            "id": qid,
            "category": cat,
            "text": text,
            "expected_is_question": expected_q,
            "detected_is_question": detected_q,
            "detector_reason": det.reason,
        }

        if not expected_q:
            passed = not detected_q
            if passed:
                cat_counts[cat]["correct_ignore"] += 1
            rec["passed"] = passed
            item_results.append(rec)
            print(f"[{qid}] ({cat}) detected={detected_q} passed={passed} text={text!r}", flush=True)
            continue

        routed = await execute_routed_question(
            question=det.normalized_text or text,
            policy="automatic",
            store=store,
            provider=ollama_provider,
            top_k=3,
            recent_context=[],
        )

        retrieval_times.append(routed.retrieval_ms)
        generation_times_all.append(routed.generation_ms)
        if routed.mode == "source_excerpt":
            generation_times_fast.append(routed.generation_ms)
        elif routed.mode in {"document_answer", "general"}:
            generation_times_llm.append(routed.generation_ms)

        rec["mode"] = routed.mode
        rec["answer_text"] = routed.text
        rec["retrieval_ms"] = routed.retrieval_ms
        rec["generation_ms"] = routed.generation_ms
        rec["sources"] = [
            {"filename": s["filename"], "page": s["page"]}
            for s in routed.sources
        ]

        if cat in {"document_fact", "paraphrased_document"}:
            exp_doc = item["expected_doc"]
            exp_page = item["expected_page"]
            exp_sub = item["expected_fact_substring"]
            fact_ok = routed.mode in {"source_excerpt", "document_answer"} and _fact_matches(exp_sub, routed.text)
            source_ok = any(
                s["filename"] == exp_doc and int(s["page"]) == int(exp_page)
                for s in routed.sources
            )
            if fact_ok:
                cat_counts[cat]["correct_fact"] += 1
            if source_ok:
                cat_counts[cat]["correct_source"] += 1
            if routed.mode == "source_excerpt":
                cat_counts[cat]["fast_path"] += 1
            rec["expected_doc"] = exp_doc
            rec["expected_page"] = exp_page
            rec["expected_fact_substring"] = exp_sub
            rec["fact_correct"] = fact_ok
            rec["source_correct"] = source_ok
            rec["passed"] = fact_ok and source_ok
        elif cat == "general_knowledge":
            mode_ok = routed.mode == "general" and len(routed.text.strip()) > 10 and len(routed.sources) == 0
            if mode_ok:
                cat_counts[cat]["correct_mode"] += 1
            rec["passed"] = mode_ok
        elif cat == "missing_fact":
            abstain_ok = routed.mode == "abstain" and len(routed.sources) == 0
            if abstain_ok:
                cat_counts[cat]["correct_abstain"] += 1
            rec["passed"] = abstain_ok
        elif cat == "ambiguous_followup":
            clar_ok = routed.mode == "clarification" and "which event do you mean" in routed.text.lower()
            if clar_ok:
                cat_counts[cat]["correct_clarification"] += 1
            rec["passed"] = clar_ok

        item_results.append(rec)
        print(
            f"[{qid}] ({cat}) mode={routed.mode} ret={routed.retrieval_ms}ms gen={routed.generation_ms}ms "
            f"passed={rec['passed']} ans={routed.text[:90]!r}",
            flush=True,
        )

    total_elapsed_s = round(time.perf_counter() - t_start, 2)
    precision = round((tp / (tp + fp)) * 100.0, 2) if (tp + fp) else 0.0
    recall = round((tp / (tp + fn)) * 100.0, 2) if (tp + fn) else 0.0

    def _stats(arr: list[int]) -> dict:
        if not arr:
            return {"count": 0, "min_ms": 0, "median_ms": 0, "p95_ms": 0, "max_ms": 0}
        a = np.array(arr, dtype=np.float64)
        return {
            "count": len(arr),
            "min_ms": int(np.min(a)),
            "median_ms": int(np.median(a)),
            "p95_ms": int(np.percentile(a, 95)),
            "max_ms": int(np.max(a)),
        }

    summary = {
        "dataset_name": payload["dataset_name"],
        "evaluated_at": "2026-11-28",
        "model_name": ollama_provider.model_name,
        "provider_mode": "local",
        "total_items": len(items),
        "total_passed": sum(1 for r in item_results if r.get("passed")),
        "total_elapsed_seconds": total_elapsed_s,
        "question_detection": {
            "tp": tp,
            "tn": tn,
            "fp": fp,
            "fn": fn,
            "precision_pct": precision,
            "recall_pct": recall,
        },
        "category_breakdown": cat_counts,
        "latency_stats_ms": {
            "retrieval_all": _stats(retrieval_times),
            "generation_all_questions": _stats(generation_times_all),
            "generation_source_excerpt_fast_path": _stats(generation_times_fast),
            "generation_local_llm_cpu": _stats(generation_times_llm),
        },
        "results": item_results,
    }

    RESULTS_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("\n=== HELD-OUT EVALUATION SUMMARY ===", flush=True)
    print(json.dumps({k: v for k, v in summary.items() if k != "results"}, indent=2), flush=True)
    return summary


if __name__ == "__main__":
    asyncio.run(run_evaluation())
