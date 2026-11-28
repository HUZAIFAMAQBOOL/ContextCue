from pathlib import Path
from backend.app.retrieval.parser import find_best_passage_in_doc, parse_pdf_file

DEMO_PDF = Path(__file__).resolve().parents[2] / "demo-data" / "winter_event_plan.pdf"


def test_parse_winter_event_pdf_keeps_page_numbers_and_finds_stall_count() -> None:
    assert DEMO_PDF.exists(), "demo-data/winter_event_plan.pdf must exist"
    doc = parse_pdf_file(DEMO_PDF)
    assert doc.filename == "winter_event_plan.pdf"
    assert len(doc.pages) == 2
    assert doc.pages[0].page_number == 1
    assert doc.pages[1].page_number == 2

    match = find_best_passage_in_doc(
        doc, "How many stalls did we approve for the winter event?"
    )
    assert match is not None
    assert match.page_number == 2
    assert "12 stalls" in match.text
    assert "The committee approved 12 stalls for the winter society event." in match.text
