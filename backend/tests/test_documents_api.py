import io
from pathlib import Path
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from backend.app.config import settings
from backend.app.main import app
from backend.app.retrieval.store import document_store

client = TestClient(app)
DEMO_PDF = Path(__file__).resolve().parents[2] / "demo-data" / "winter_event_plan.pdf"
DEMO_TXT = Path(__file__).resolve().parents[2] / "demo-data" / "spring_hackathon_plan.txt"
AUTH_HEADERS = {"X-Session-Token": settings.session_token}


def setup_function() -> None:
    document_store._persist = False
    document_store.clear_all()


def teardown_function() -> None:
    document_store.clear_all()


def test_step_3_1_upload_list_select_and_delete_pdf_and_txt() -> None:
    # 1. Initially empty
    res_list = client.get("/documents", headers=AUTH_HEADERS)
    assert res_list.status_code == 200
    assert res_list.json()["documents"] == []

    # 2. Upload winter_event_plan.pdf -> shows as ready with 2 pages
    pdf_bytes = DEMO_PDF.read_bytes()
    res_up = client.post(
        "/documents",
        headers=AUTH_HEADERS,
        files={"file": ("winter_event_plan.pdf", pdf_bytes, "application/pdf")},
    )
    assert res_up.status_code == 200, res_up.text
    doc = res_up.json()["document"]
    assert doc["filename"] == "winter_event_plan.pdf"
    assert doc["status"] == "ready"
    assert doc["page_count"] == 2
    assert doc["selected"] is True
    assert doc["version"] == 1
    doc_id = doc["doc_id"]

    # 3. Upload spring_hackathon_plan.txt -> shows as ready
    txt_bytes = DEMO_TXT.read_bytes()
    res_txt = client.post(
        "/documents",
        headers=AUTH_HEADERS,
        files={"file": ("spring_hackathon_plan.txt", txt_bytes, "text/plain")},
    )
    assert res_txt.status_code == 200
    txt_doc = res_txt.json()["document"]
    assert txt_doc["status"] == "ready"
    assert txt_doc["file_type"] == "txt"

    # 4. List shows both documents
    res_list2 = client.get("/documents", headers=AUTH_HEADERS)
    assert res_list2.status_code == 200
    docs = res_list2.json()["documents"]
    assert len(docs) == 2

    # 5. Deselect and re-select PDF
    res_patch = client.patch(
        f"/documents/{doc_id}",
        headers=AUTH_HEADERS,
        json={"selected": False},
    )
    assert res_patch.status_code == 200
    assert res_patch.json()["document"]["selected"] is False

    res_patch_on = client.patch(
        f"/documents/{doc_id}",
        headers=AUTH_HEADERS,
        json={"selected": True},
    )
    assert res_patch_on.status_code == 200
    assert res_patch_on.json()["document"]["selected"] is True

    # 6. Delete PDF -> disappears from list
    res_del = client.delete(f"/documents/{doc_id}", headers=AUTH_HEADERS)
    assert res_del.status_code == 200
    assert res_del.json()["deleted"] is True

    res_list3 = client.get("/documents", headers=AUTH_HEADERS)
    remaining_ids = [d["doc_id"] for d in res_list3.json()["documents"]]
    assert doc_id not in remaining_ids
    assert len(remaining_ids) == 1


def test_step_3_1_clear_errors_for_scanned_corrupted_or_unsupported_files() -> None:
    # 1. Blank/scanned PDF with 0 extractable text -> 400 with clear message
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    buf = io.BytesIO()
    writer.write(buf)
    blank_pdf_bytes = buf.getvalue()

    res_scanned = client.post(
        "/documents",
        headers=AUTH_HEADERS,
        files={"file": ("scanned_handout.pdf", blank_pdf_bytes, "application/pdf")},
    )
    assert res_scanned.status_code == 400
    detail = res_scanned.json()["detail"]
    assert "No readable text found" in detail
    assert "Scanned PDFs / OCR are not supported" in detail

    # 2. Corrupted PDF bytes -> 400 with clear message
    res_corrupt = client.post(
        "/documents",
        headers=AUTH_HEADERS,
        files={"file": ("broken.pdf", b"not-a-valid-pdf-header", "application/pdf")},
    )
    assert res_corrupt.status_code == 400
    assert "Could not read PDF" in res_corrupt.json()["detail"]

    # 3. Valid .docx upload -> parsed and indexed as ready
    import zipfile

    docx_buf = io.BytesIO()
    with zipfile.ZipFile(docx_buf, "w") as zf:
        zf.writestr(
            "word/document.xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            "<w:body><w:p><w:r><w:t>Lab 08 submission deadline is Friday at 5:00 PM.</w:t></w:r></w:p></w:body>"
            "</w:document>",
        )
    res_docx = client.post(
        "/documents",
        headers=AUTH_HEADERS,
        files={"file": ("lab_notes.docx", docx_buf.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert res_docx.status_code == 200
    assert res_docx.json()["document"]["file_type"] == "docx"

    # 4. Unsupported file type (.exe) -> 400 with clear message
    res_bad = client.post(
        "/documents",
        headers=AUTH_HEADERS,
        files={"file": ("archive.exe", b"MZfake", "application/octet-stream")},
    )
    assert res_bad.status_code == 400
    assert "Only text-based .pdf, .docx, and .txt files are supported" in res_bad.json()["detail"]
