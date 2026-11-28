from pathlib import Path
from backend.app.retrieval.store import document_store

DEMO_PDF = Path(__file__).resolve().parents[2] / "demo-data" / "winter_event_plan.pdf"
DEMO_TXT = Path(__file__).resolve().parents[2] / "demo-data" / "spring_hackathon_plan.txt"


def setup_function() -> None:
    document_store._persist = False
    document_store.clear_all()


def teardown_function() -> None:
    document_store.clear_all()


def test_step_3_2_hybrid_fts5_and_semantic_rrf_finds_paraphrased_passages() -> None:
    """
    Step 3.2 verification:
    - Upload winter_event_plan.pdf and spring_hackathon_plan.txt.
    - Indexes (chunks, CPU all-MiniLM-L6-v2 embeddings, SQLite FTS5 rows) are built at upload time.
    - Every chunk keeps doc_id, filename, page_number, and version metadata.
    - Paraphrased questions that do NOT use the exact document words ('stalls', 'catering', 'Sara Ahmed')
      still retrieve the right passage and exact page number via semantic ranking + RRF fusion.
    """
    pdf_rec = document_store.upload_document("winter_event_plan.pdf", DEMO_PDF.read_bytes())
    txt_rec = document_store.upload_document("spring_hackathon_plan.txt", DEMO_TXT.read_bytes())

    assert pdf_rec.chunk_count > 0
    assert txt_rec.chunk_count > 0
    assert document_store.index.chunk_count == pdf_rec.chunk_count + txt_rec.chunk_count

    # 1. Paraphrased question for "The committee approved 12 stalls for the winter society event." (Page 2)
    # Uses "vendor booths" / "kiosks" instead of "stalls"
    paraphrased_stalls = "What number of vendor booths were authorized for the winter gathering?"
    results_stalls = document_store.search_passages(paraphrased_stalls, top_k=3)
    assert len(results_stalls) > 0
    top_stall = results_stalls[0]
    assert top_stall.chunk.filename == "winter_event_plan.pdf"
    assert top_stall.chunk.page_number == 2
    assert top_stall.chunk.version == 1
    assert "12 stalls" in top_stall.chunk.text

    # 2. Paraphrased question for "Total approved catering budget is 450 dollars for hot beverages." (Page 2)
    # Uses "warm drinks spending allowance" instead of "catering budget / hot beverages"
    paraphrased_food = "What is the spending allowance for warm drinks and refreshments?"
    results_food = document_store.search_passages(paraphrased_food, top_k=3)
    assert len(results_food) > 0
    top_food = results_food[0]
    assert top_food.chunk.filename == "winter_event_plan.pdf"
    assert top_food.chunk.page_number == 2
    assert "450 dollars" in top_food.chunk.text

    # 3. Paraphrased question for "Safety coordinator: Sara Ahmed." (Page 1)
    # Uses "who is in charge of security and safety" instead of "Safety coordinator"
    paraphrased_coord = "Who is the person in charge of security and safety?"
    results_coord = document_store.search_passages(paraphrased_coord, top_k=3)
    assert len(results_coord) > 0
    top_coord = results_coord[0]
    assert top_coord.chunk.filename == "winter_event_plan.pdf"
    assert top_coord.chunk.page_number == 1
    assert "Sara Ahmed" in top_coord.chunk.text

    # 4. Paraphrased question for spring_hackathon_plan.txt ("The organizing committee approved 18 team tables...")
    paraphrased_hack = "How many group desks were authorized for the spring programming competition?"
    results_hack = document_store.search_passages(paraphrased_hack, top_k=3)
    assert len(results_hack) > 0
    top_hack = results_hack[0]
    assert top_hack.chunk.filename == "spring_hackathon_plan.txt"
    assert top_hack.chunk.page_number == 1
    assert "18 team tables" in top_hack.chunk.text

    # 5. Unrelated general CS question ("What is a relational database?") must return 0 document passages
    unrelated = document_store.search_passages("What is a relational database?", top_k=3)
    assert unrelated == []
