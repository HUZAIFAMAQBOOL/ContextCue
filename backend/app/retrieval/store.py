import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from backend.app.retrieval.index import HybridRetrievalIndex, RankedChunk
from backend.app.retrieval.parser import (
    ParsedDocument,
    ParsedPage,
    parse_docx_bytes,
    parse_pdf_bytes,
    parse_txt_bytes,
)

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".docx"}
DEFAULT_STORAGE_DIR = Path(__file__).resolve().parents[3] / ".local_docs"


@dataclass
class StoredDocumentRecord:
    doc_id: str
    filename: str
    file_type: str
    size_bytes: int
    page_count: int
    chunk_count: int
    unreadable_pages: list[int]
    content_hash: str
    version: int
    status: str
    selected: bool
    uploaded_at_ms: int
    parsed_doc: ParsedDocument = field(repr=False)

    def to_metadata_dict(self) -> dict:
        return {
            "doc_id": self.doc_id,
            "filename": self.filename,
            "file_type": self.file_type,
            "size_bytes": self.size_bytes,
            "page_count": self.page_count,
            "chunk_count": self.chunk_count,
            "unreadable_pages": self.unreadable_pages,
            "content_hash": self.content_hash,
            "version": self.version,
            "status": self.status,
            "selected": self.selected,
            "uploaded_at_ms": self.uploaded_at_ms,
        }


class DocumentStore:
    """
    Step 3.1 & 3.2 document manager for uploading, listing, selecting, deleting,
    chunking, and hybrid-indexing (SQLite FTS5 + ONNX all-MiniLM-L6-v2 + RRF)
    text-based PDF and TXT files.
    """

    def __init__(self, storage_dir: Path | None = None, persist: bool = True) -> None:
        self._docs: dict[str, StoredDocumentRecord] = {}
        self._collection_version: int = 0
        self._filename_versions: dict[str, int] = {}
        self.index = HybridRetrievalIndex()
        self._persist = persist
        self._storage_dir = storage_dir or DEFAULT_STORAGE_DIR
        if self._persist:
            self._load_persisted_documents()

    def _manifest_path(self) -> Path:
        return self._storage_dir / "manifest.json"

    def _save_manifest(self) -> None:
        if not self._persist:
            return
        self._storage_dir.mkdir(parents=True, exist_ok=True)
        payload = {
            "collection_version": self._collection_version,
            "filename_versions": self._filename_versions,
            "docs": [
                {
                    "doc_id": r.doc_id,
                    "filename": r.filename,
                    "selected": r.selected,
                    "version": r.version,
                    "uploaded_at_ms": r.uploaded_at_ms,
                }
                for r in self._docs.values()
            ],
        }
        self._manifest_path().write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def _load_persisted_documents(self) -> None:
        manifest_file = self._manifest_path()
        if not manifest_file.exists():
            return
        try:
            payload = json.loads(manifest_file.read_text(encoding="utf-8"))
            self._filename_versions = dict(payload.get("filename_versions", {}))
            for item in payload.get("docs", []):
                filename = item.get("filename", "")
                raw_path = self._storage_dir / filename
                if not filename or not raw_path.exists():
                    continue
                raw_bytes = raw_path.read_bytes()
                ext = Path(filename).suffix.lower()
                if ext == ".pdf":
                    parsed = parse_pdf_bytes(raw_bytes, filename=filename)
                    ftype = "pdf"
                elif ext == ".docx":
                    parsed = parse_docx_bytes(raw_bytes, filename=filename)
                    ftype = "docx"
                else:
                    parsed = parse_txt_bytes(raw_bytes, filename=filename)
                    ftype = "txt"
                version = int(item.get("version", 1))
                doc_id = item.get("doc_id") or f"doc_{parsed.content_hash[:8]}_v{version}"
                parsed.doc_id = doc_id
                for page in parsed.pages:
                    page.doc_id = doc_id
                chunks = self.index.index_document(parsed, version=version)
                self._docs[doc_id] = StoredDocumentRecord(
                    doc_id=doc_id,
                    filename=filename,
                    file_type=ftype,
                    size_bytes=len(raw_bytes),
                    page_count=len(parsed.pages),
                    chunk_count=len(chunks),
                    unreadable_pages=parsed.unreadable_pages,
                    content_hash=parsed.content_hash,
                    version=version,
                    status="ready",
                    selected=bool(item.get("selected", True)),
                    uploaded_at_ms=int(item.get("uploaded_at_ms", int(time.time() * 1000))),
                    parsed_doc=parsed,
                )
            self._collection_version = int(payload.get("collection_version", len(self._docs)))
        except Exception:
            pass

    @property
    def collection_version(self) -> int:
        return self._collection_version

    @property
    def index_ready(self) -> bool:
        return any(doc.selected and doc.status == "ready" for doc in self._docs.values())

    def upload_document(self, filename: str, raw_bytes: bytes, selected: bool = True) -> StoredDocumentRecord:
        clean_name = Path(filename or "").name.strip()
        if not clean_name:
            raise ValueError("Filename cannot be empty.")

        ext = Path(clean_name).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise ValueError(
                f"Unsupported file format '{ext or clean_name}'. Only text-based .pdf, .docx, and .txt files are supported."
            )

        if ext == ".pdf":
            parsed = parse_pdf_bytes(raw_bytes, filename=clean_name)
            file_type = "pdf"
        elif ext == ".docx":
            parsed = parse_docx_bytes(raw_bytes, filename=clean_name)
            file_type = "docx"
        else:
            parsed = parse_txt_bytes(raw_bytes, filename=clean_name)
            file_type = "txt"

        # If a file with the same filename already exists, replace it and remove old chunks/embeddings
        existing_ids = [
            doc_id for doc_id, rec in self._docs.items() if rec.filename.lower() == clean_name.lower()
        ]
        for old_id in existing_ids:
            self._docs.pop(old_id, None)
            self.index.remove_document(old_id)

        next_file_version = self._filename_versions.get(clean_name.lower(), 0) + 1
        self._filename_versions[clean_name.lower()] = next_file_version

        doc_id = f"doc_{parsed.content_hash[:8]}_v{next_file_version}"
        parsed.doc_id = doc_id
        for page in parsed.pages:
            page.doc_id = doc_id

        # Step 3.2: Build chunks, CPU embeddings, and SQLite FTS5 rows immediately at upload time (before the meeting)
        chunks = self.index.index_document(parsed, version=next_file_version)

        record = StoredDocumentRecord(
            doc_id=doc_id,
            filename=clean_name,
            file_type=file_type,
            size_bytes=len(raw_bytes),
            page_count=len(parsed.pages),
            chunk_count=len(chunks),
            unreadable_pages=parsed.unreadable_pages,
            content_hash=parsed.content_hash,
            version=next_file_version,
            status="ready",
            selected=selected,
            uploaded_at_ms=int(time.time() * 1000),
            parsed_doc=parsed,
        )
        self._docs[doc_id] = record
        self._collection_version += 1
        if self._persist:
            self._storage_dir.mkdir(parents=True, exist_ok=True)
            (self._storage_dir / clean_name).write_bytes(raw_bytes)
            self._save_manifest()
        return record

    def list_documents(self) -> list[dict]:
        records = sorted(self._docs.values(), key=lambda r: r.uploaded_at_ms, reverse=True)
        return [r.to_metadata_dict() for r in records]

    def get_document(self, doc_id: str) -> StoredDocumentRecord | None:
        return self._docs.get(doc_id)

    def set_selected(self, doc_id: str, selected: bool) -> StoredDocumentRecord:
        record = self._docs.get(doc_id)
        if not record:
            raise KeyError(f"Document '{doc_id}' not found.")
        record.selected = bool(selected)
        self._collection_version += 1
        self._save_manifest()
        return record

    def delete_document(self, doc_id: str) -> bool:
        rec = self._docs.pop(doc_id, None)
        removed = rec is not None
        if removed:
            self.index.remove_document(doc_id)
            self._collection_version += 1
            if self._persist and rec is not None:
                raw_path = self._storage_dir / rec.filename
                if raw_path.exists():
                    raw_path.unlink(missing_ok=True)
                self._save_manifest()
        return removed

    def clear_all(self) -> None:
        if self._persist:
            for rec in list(self._docs.values()):
                raw_path = self._storage_dir / rec.filename
                if raw_path.exists():
                    raw_path.unlink(missing_ok=True)
            if self._manifest_path().exists():
                self._manifest_path().unlink(missing_ok=True)
        self._docs.clear()
        self._filename_versions.clear()
        self._collection_version = 0
        self.index.clear()

    def get_selected_documents(self, doc_ids: list[str] | None = None) -> list[StoredDocumentRecord]:
        if doc_ids is not None:
            id_set = set(doc_ids)
            return [r for r in self._docs.values() if r.doc_id in id_set and r.status == "ready"]
        return [r for r in self._docs.values() if r.selected and r.status == "ready"]

    def search_passages(
        self,
        question: str,
        doc_ids: list[str] | None = None,
        top_k: int = 3,
    ) -> list[RankedChunk]:
        candidates = self.get_selected_documents(doc_ids)
        if not candidates:
            return []
        allowed_ids = {rec.doc_id for rec in candidates}
        return self.index.search(query=question, allowed_doc_ids=allowed_ids, top_k=top_k)

    def find_best_passage(self, question: str, doc_ids: list[str] | None = None) -> ParsedPage | None:
        ranked = self.search_passages(question=question, doc_ids=doc_ids, top_k=1)
        if not ranked:
            return None
        top = ranked[0].chunk
        return ParsedPage(
            doc_id=top.doc_id,
            filename=top.filename,
            page_number=top.page_number,
            text=top.text,
        )

    def get_overview_chunks(self, doc_ids: list[str] | None = None, max_chunks: int = 4) -> list[RankedChunk]:
        """
        Returns the leading chunks (e.g., page 1 title, topics, objectives, table of contents)
        of all selected documents so broad overview questions like 'What is the summary of the document?'
        or 'Tell me the roadmap / what I have to study or submit' are grounded in the actual document text!
        """
        candidates = self.get_selected_documents(doc_ids)
        if not candidates:
            return []
        allowed_ids = {rec.doc_id for rec in candidates}
        doc_chunks = [c for c in self.index._chunks.values() if c.doc_id in allowed_ids]
        doc_chunks.sort(key=lambda c: (c.doc_id, c.page_number, c.chunk_index))
        selected_chunks = doc_chunks[:max_chunks]
        return [
            RankedChunk(
                chunk=c,
                rrf_score=0.05,
                fts_rank=1,
                semantic_rank=1,
                cosine_similarity=0.50,
                retrieval_ms=1,
            )
            for c in selected_chunks
        ]

    def get_vocabulary_hint(self, max_chars: int = 320) -> str:
        """
        Extracts key capitalized terms, proper nouns, and topic words from selected documents
        to pass into Whisper's initial_prompt so domain words (e.g. 'Persian Empire') are recognized accurately.
        """
        import re
        from backend.app.audio.stt import DEFAULT_INITIAL_PROMPT

        candidates = self.get_selected_documents()
        if not candidates:
            return DEFAULT_INITIAL_PROMPT

        terms: list[str] = []
        seen: set[str] = set()
        for rec in candidates:
            # Include filename stem words
            stem = Path(rec.filename).stem.replace("_", " ").replace("-", " ").strip()
            if stem and stem.lower() not in seen:
                seen.add(stem.lower())
                terms.append(stem)

            for page in rec.parsed_doc.pages[:10]:
                # Extract capitalized phrases / proper nouns (e.g. "Persian Empire", "Roman Empire", "Sara Ahmed", "M. Abdullah Baig")
                for match in re.findall(r"\b(?:[A-Z]\.\s+)?[A-Z][a-zA-Z]{2,}(?:\s+[A-Z][a-zA-Z]{2,}){0,2}\b", page.text):
                    low = match.lower()
                    if low not in seen and low not in {"the", "this", "that", "page", "section"}:
                        seen.add(low)
                        terms.append(match)
                        if len(terms) >= 40:
                            break
                if len(terms) >= 40:
                    break

        if not terms:
            return DEFAULT_INITIAL_PROMPT

        vocab_str = ", ".join(terms)[:max_chars]
        return f"{DEFAULT_INITIAL_PROMPT} Active document topics: {vocab_str}."


document_store = DocumentStore()
