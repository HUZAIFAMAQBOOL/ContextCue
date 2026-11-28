import hashlib
import io
import re
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from pathlib import Path
from pypdf import PdfReader


@dataclass
class ParsedPage:
    doc_id: str
    filename: str
    page_number: int
    text: str


@dataclass
class ParsedDocument:
    doc_id: str
    filename: str
    content_hash: str
    pages: list[ParsedPage]
    unreadable_pages: list[int]


STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "did", "do", "does",
    "we", "you", "they", "for", "to", "in", "on", "of", "and", "or",
    "how", "many", "what", "when", "where", "who", "which", "tell", "me",
    "about", "our", "this", "that",
}


def parse_pdf_file(pdf_path: str | Path, doc_id: str | None = None) -> ParsedDocument:
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF file not found: {path}")

    raw_bytes = path.read_bytes()
    return parse_pdf_bytes(raw_bytes, filename=path.name, doc_id=doc_id)


def parse_pdf_bytes(raw_bytes: bytes, filename: str, doc_id: str | None = None) -> ParsedDocument:
    if not raw_bytes:
        raise ValueError(f"PDF file '{filename}' is empty (0 bytes).")

    content_hash = hashlib.sha256(raw_bytes).hexdigest()[:16]
    resolved_doc_id = doc_id or f"doc_{content_hash[:8]}"

    try:
        reader = PdfReader(io.BytesIO(raw_bytes))
    except Exception as exc:
        raise ValueError(f"Could not read PDF '{filename}': invalid or corrupted PDF format.") from exc

    if len(reader.pages) == 0:
        raise ValueError(f"PDF '{filename}' contains 0 pages.")

    pages: list[ParsedPage] = []
    unreadable_pages: list[int] = []

    for idx, page in enumerate(reader.pages, start=1):
        extracted = (page.extract_text() or "").strip()
        if not extracted:
            unreadable_pages.append(idx)
            continue
        pages.append(
            ParsedPage(
                doc_id=resolved_doc_id,
                filename=filename,
                page_number=idx,
                text=extracted,
            )
        )

    if not pages:
        raise ValueError(
            f"No readable text found in '{filename}' (pages {unreadable_pages}). Scanned PDFs / OCR are not supported."
        )

    return ParsedDocument(
        doc_id=resolved_doc_id,
        filename=filename,
        content_hash=content_hash,
        pages=pages,
        unreadable_pages=unreadable_pages,
    )


def parse_txt_file(txt_path: str | Path, doc_id: str | None = None) -> ParsedDocument:
    path = Path(txt_path)
    if not path.exists():
        raise FileNotFoundError(f"TXT file not found: {path}")

    raw_bytes = path.read_bytes()
    return parse_txt_bytes(raw_bytes, filename=path.name, doc_id=doc_id)


def parse_txt_bytes(raw_bytes: bytes, filename: str, doc_id: str | None = None) -> ParsedDocument:
    if not raw_bytes:
        raise ValueError(f"Text file '{filename}' is empty.")
    content_hash = hashlib.sha256(raw_bytes).hexdigest()[:16]
    resolved_doc_id = doc_id or f"doc_{content_hash[:8]}"
    text = raw_bytes.decode("utf-8", errors="replace").strip()
    if not text:
        raise ValueError(f"Text file '{filename}' contains only whitespace and no readable text.")

    return ParsedDocument(
        doc_id=resolved_doc_id,
        filename=filename,
        content_hash=content_hash,
        pages=[
            ParsedPage(
                doc_id=resolved_doc_id,
                filename=filename,
                page_number=1,
                text=text,
            )
        ],
        unreadable_pages=[],
    )


def parse_docx_file(docx_path: str | Path, doc_id: str | None = None) -> ParsedDocument:
    path = Path(docx_path)
    if not path.exists():
        raise FileNotFoundError(f"DOCX file not found: {path}")

    raw_bytes = path.read_bytes()
    return parse_docx_bytes(raw_bytes, filename=path.name, doc_id=doc_id)


def parse_docx_bytes(raw_bytes: bytes, filename: str, doc_id: str | None = None) -> ParsedDocument:
    """
    Extracts paragraphs and table rows from a .docx Word document using Python's built-in
    `zipfile` and `xml.etree.ElementTree`, splitting on explicit Word page breaks (`w:br w:type="page"`
    or `w:lastRenderedPageBreak`) or grouping every ~2,200 characters into virtual pages.
    """
    if not raw_bytes:
        raise ValueError(f"DOCX file '{filename}' is empty (0 bytes).")

    content_hash = hashlib.sha256(raw_bytes).hexdigest()[:16]
    resolved_doc_id = doc_id or f"doc_{content_hash[:8]}"

    try:
        with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
            if "word/document.xml" not in zf.namelist():
                raise ValueError(f"Could not read DOCX '{filename}': missing word/document.xml.")
            xml_bytes = zf.read("word/document.xml")
    except zipfile.BadZipFile as exc:
        raise ValueError(f"Could not read DOCX '{filename}': invalid or corrupted .docx archive.") from exc

    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        raise ValueError(f"Could not parse DOCX XML in '{filename}'.") from exc

    w_ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    pages_lines: list[list[str]] = [[]]
    current_char_count = 0

    def _flush_page() -> None:
        nonlocal current_char_count
        if pages_lines[-1]:
            pages_lines.append([])
            current_char_count = 0

    body = root.find(f"{w_ns}body")
    container = body if body is not None else root

    for elem in container:
        tag = elem.tag
        # Paragraph
        if tag == f"{w_ns}p":
            para_parts: list[str] = []
            saw_page_break = False
            for node in elem.iter():
                if node.tag == f"{w_ns}t" and node.text:
                    para_parts.append(node.text)
                elif node.tag == f"{w_ns}tab":
                    para_parts.append(" ")
                elif node.tag == f"{w_ns}br":
                    br_type = node.attrib.get(f"{w_ns}type") or node.attrib.get("type")
                    if br_type == "page":
                        saw_page_break = True
                    else:
                        para_parts.append("\n")
                elif node.tag == f"{w_ns}lastRenderedPageBreak":
                    saw_page_break = True

            line = "".join(para_parts).strip()
            if saw_page_break and pages_lines[-1]:
                _flush_page()
            if line:
                pages_lines[-1].append(line)
                current_char_count += len(line)
                if current_char_count >= 2400:
                    _flush_page()

        # Table: keep each row together with pipe separators so headers and cells stay paired
        elif tag == f"{w_ns}tbl":
            for row in elem.findall(f".//{w_ns}tr"):
                cells: list[str] = []
                for cell in row.findall(f".//{w_ns}tc"):
                    cell_texts = [t.text for t in cell.findall(f".//{w_ns}t") if t.text]
                    cell_str = " ".join("".join(cell_texts).split())
                    if cell_str:
                        cells.append(cell_str)
                if cells:
                    row_line = " | ".join(cells)
                    pages_lines[-1].append(row_line)
                    current_char_count += len(row_line)
            if current_char_count >= 2400:
                _flush_page()

    pages: list[ParsedPage] = []
    for idx, lines in enumerate(pages_lines, start=1):
        joined = "\n".join(lines).strip()
        if joined:
            pages.append(
                ParsedPage(
                    doc_id=resolved_doc_id,
                    filename=filename,
                    page_number=len(pages) + 1,
                    text=joined,
                )
            )

    if not pages:
        raise ValueError(f"No readable text found in DOCX '{filename}'.")

    return ParsedDocument(
        doc_id=resolved_doc_id,
        filename=filename,
        content_hash=content_hash,
        pages=pages,
        unreadable_pages=[],
    )


def find_best_passage_in_doc(doc: ParsedDocument, question: str) -> ParsedPage | None:
    """
    Step 1.8 keyword passage matcher across parsed PDF/TXT pages.
    Splits each page into sentence/paragraph passages and returns the best matching passage
    with its exact page number.
    """
    tokens = [
        t
        for t in re.findall(r"[a-z0-9]+", question.lower())
        if t not in STOPWORDS and len(t) > 1
    ]
    if not tokens:
        return None

    best_score = 0
    best_match: ParsedPage | None = None

    for page in doc.pages:
        # Split page into individual sentences/lines so the excerpt is crisp
        raw_passages = [
            p.strip()
            for p in re.split(r"(?<=[.!?])\s+|\n+", page.text)
            if p.strip()
        ]
        for passage in raw_passages:
            lower_p = passage.lower()
            score = sum(1 for tok in tokens if tok in lower_p)
            if score > best_score:
                best_score = score
                best_match = ParsedPage(
                    doc_id=page.doc_id,
                    filename=page.filename,
                    page_number=page.page_number,
                    text=passage,
                )

    # Require at least 2 matching content words (or 1 if question only had 1 content word)
    min_required = 1 if len(tokens) == 1 else 2
    if best_score >= min_required:
        return best_match
    return None
