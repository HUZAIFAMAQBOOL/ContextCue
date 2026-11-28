from fastapi.testclient import TestClient
from backend.app.config import settings
from backend.app.main import app
from backend.app.retrieval.store import DocumentStore, document_store

client = TestClient(app)
AUTH_HEADERS = {"X-Session-Token": settings.session_token}


def setup_function() -> None:
    document_store._persist = False
    document_store.clear_all()


def teardown_function() -> None:
    document_store.clear_all()


def test_step_3_3_replacing_file_increments_version_and_purges_old_numbers() -> None:
    """
    Step 3.3 verification:
    - Upload v1 of an event plan stating "The committee approved 12 stalls" and "$450 catering budget".
    - Verify search finds 12 stalls and $450 with version=1.
    - Replace the same filename with an updated plan (v2) stating "The committee approved 20 stalls"
      and "$750 catering budget".
    - Verify:
      1. The document version increments to v2 and collection_version increments.
      2. Old chunks and embeddings from v1 are completely removed from SQLite FTS5 and the embedding store.
      3. Searching for stalls or budget returns ONLY the new v2 numbers (20 stalls, $750) and NEVER the old v1 numbers (12 stalls, $450).
    """
    plan_v1 = (
        "Winter Society Event Plan — Draft\n"
        "The committee approved 12 stalls for the winter society event.\n"
        "Total approved catering budget is 450 dollars for hot beverages.\n"
    ).encode("utf-8")

    res_v1 = client.post(
        "/documents",
        headers=AUTH_HEADERS,
        files={"file": ("event_plan.txt", plan_v1, "text/plain")},
    )
    assert res_v1.status_code == 200
    doc_v1 = res_v1.json()["document"]
    assert doc_v1["version"] == 1
    coll_v1 = res_v1.json()["collection_version"]

    # Confirm v1 numbers are indexed
    matches_v1 = document_store.search_passages("How many stalls did we approve for the winter event?", top_k=3)
    assert len(matches_v1) > 0
    assert "12 stalls" in matches_v1[0].chunk.text
    assert matches_v1[0].chunk.version == 1

    # Replace event_plan.txt with v2 containing updated numbers (20 stalls, 750 dollars)
    plan_v2 = (
        "Winter Society Event Plan — Final Revised\n"
        "The committee approved 20 stalls for the winter society event.\n"
        "Total approved catering budget is 750 dollars for hot beverages.\n"
    ).encode("utf-8")

    res_v2 = client.post(
        "/documents",
        headers=AUTH_HEADERS,
        files={"file": ("event_plan.txt", plan_v2, "text/plain")},
    )
    assert res_v2.status_code == 200
    doc_v2 = res_v2.json()["document"]
    assert doc_v2["version"] == 2
    assert doc_v2["doc_id"] != doc_v1["doc_id"]
    assert res_v2.json()["collection_version"] > coll_v1

    # Only 1 document should exist in the store (v2 replaced v1)
    docs_list = client.get("/documents", headers=AUTH_HEADERS).json()["documents"]
    assert len(docs_list) == 1
    assert docs_list[0]["version"] == 2

    # Ensure zero chunks from doc_v1 remain in FTS5 or vector store
    all_indexed_texts = [c.text for c in document_store.index._chunks.values()]
    assert not any("12 stalls" in t for t in all_indexed_texts)
    assert not any("450 dollars" in t for t in all_indexed_texts)

    # Querying stalls or budget must return v2 numbers (20 stalls, 750 dollars)
    matches_v2 = document_store.search_passages("How many stalls did we approve for the winter event?", top_k=3)
    assert len(matches_v2) > 0
    assert "20 stalls" in matches_v2[0].chunk.text
    assert "12 stalls" not in matches_v2[0].chunk.text
    assert matches_v2[0].chunk.version == 2

    budget_v2 = document_store.search_passages("What is the catering budget for hot beverages?", top_k=3)
    assert len(budget_v2) > 0
    assert "750 dollars" in budget_v2[0].chunk.text
    assert "450 dollars" not in budget_v2[0].chunk.text


def test_step_3_3_deleting_file_removes_all_chunks_and_embeddings() -> None:
    """
    Step 3.3 verification:
    - Deleting a document removes its record, its SQLite FTS5 rows, and its embedding vectors immediately.
    """
    ds = DocumentStore(persist=False)
    rec = ds.upload_document(
        "temp_notes.txt",
        b"The emergency backup generator fuel budget is 320 dollars.",
    )
    assert ds.index.chunk_count > 0
    assert len(ds.index._embeddings) == ds.index.chunk_count

    # Before delete: passage is found
    found = ds.search_passages("What is the backup generator fuel budget?")
    assert len(found) == 1
    assert "320 dollars" in found[0].chunk.text

    # Delete document
    assert ds.delete_document(rec.doc_id) is True
    assert ds.index.chunk_count == 0
    assert len(ds.index._embeddings) == 0

    # Verify SQLite FTS5 table also has 0 rows for this doc_id
    cur = ds.index._conn.execute("SELECT COUNT(*) FROM chunks_fts WHERE doc_id = ?", (rec.doc_id,))
    assert cur.fetchone()[0] == 0

    # After delete: search returns empty list
    assert ds.search_passages("What is the backup generator fuel budget?") == []
