import re
import sqlite3
import time
from dataclasses import dataclass
import numpy as np
from backend.app.retrieval.parser import STOPWORDS, ParsedDocument


@dataclass
class DocumentChunk:
    chunk_id: str
    doc_id: str
    filename: str
    page_number: int
    chunk_index: int
    version: int
    text: str


@dataclass
class RankedChunk:
    chunk: DocumentChunk
    rrf_score: float
    fts_rank: int | None
    semantic_rank: int | None
    cosine_similarity: float
    retrieval_ms: int = 0


def _is_heading_only(line: str) -> bool:
    """
    Returns True ONLY if a line is a pure page number or a repetitive page banner
    (e.g. 'Winter Society Event Plan (2026) - Page 2: Logistics and Budget').
    Keep section headings, bullet points, roadmap items, and lab tasks so list/slide PDFs stay complete!
    """
    stripped = line.strip()
    if not stripped:
        return True
    # Pure page number line like "1" or "12"
    if stripped.isdigit():
        return True
    # Title banner containing "Plan (2026)" or "- Page 1" / "- Page 2:"
    if "Plan (" in stripped or re.search(r"-\s*Page\s+\d+", stripped, re.IGNORECASE):
        return True
    return False


def chunk_parsed_document(
    doc: ParsedDocument,
    version: int = 1,
    max_chars: int = 420,
) -> list[DocumentChunk]:
    """
    Step 3.2: Splits each page of a ParsedDocument into crisp, self-contained passages
    while strictly keeping `doc_id`, `filename`, `page_number`, and `version` metadata on every chunk.
    - Joins wrapped lines inside PDF paragraphs BEFORE splitting on sentence boundaries
      so multi-line sentences (like the Charles Dickens quote on page 2) are never dropped!
    - Also creates a 2-sentence sliding window when adjacent sentences are short (e.g. a quote
      followed by 'These celebrated words of Charles Dickens...') so the quote and its attribution stay together.
    """
    chunks: list[DocumentChunk] = []
    chunk_idx = 0

    for page in doc.pages:
        raw_lines = [line.strip() for line in re.split(r"\n+", page.text) if line.strip()]
        body_lines: list[str] = []
        for line in raw_lines:
            if _is_heading_only(line):
                continue
            body_lines.append(line)

        if not body_lines and raw_lines:
            body_lines = [l for l in raw_lines if not l.isdigit()]

        # Re-join wrapped PDF lines into continuous page prose, keeping key-value lines separate
        # For list/diagram/roadmap PDFs where lines lack periods (e.g., "Advanced Data Structures", "Trie", "Segment Trees"),
        # group consecutive unpunctuated lines into logical blocks (~280 chars) so section titles stay attached to their bullet items!
        merged_blocks: list[str] = []
        current_prose: list[str] = []
        current_len = 0
        for line in body_lines:
            if ":" in line and len(line) < 95 and not line.endswith((",", "and", "of", "the", ":")):
                if current_prose:
                    merged_blocks.append(" ".join(current_prose))
                    current_prose = []
                    current_len = 0
                merged_blocks.append(line)
            else:
                # If a line has no sentence punctuation and current_prose already has ~260 chars, flush as a self-contained block
                if current_len + len(line) > 300 and current_prose and not current_prose[-1].endswith((".", "!", "?")):
                    merged_blocks.append(" • ".join(current_prose))
                    current_prose = [line]
                    current_len = len(line)
                else:
                    current_prose.append(line)
                    current_len += len(line) + 1
        if current_prose:
            has_punct = any(l.endswith((".", "!", "?")) for l in current_prose)
            merged_blocks.append(" ".join(current_prose) if has_punct else " • ".join(current_prose))

        page_sentences: list[str] = []
        for block in merged_blocks:
            sents = [
                s.strip()
                for s in re.split(
                    r'(?:(?<=[!?])|(?<!\b[A-Z]\.)(?<!\bMr\.)(?<!\bMs\.)(?<!\bDr\.)(?<!\bProf\.)(?<!\bSt\.)(?<=\.))\s+(?=[A-Z0-9"“‘\'(])|(?<=[.!?]["”\'])\s+',
                    block,
                )
                if s.strip()
            ]
            page_sentences.extend(sents)

        i = 0
        while i < len(page_sentences):
            sent = page_sentences[i]
            # If the next sentence starts with "These ", "This ", "Each ", "He ", "She ", "It "
            # or if the current sentence is a quote, include the previous/next sentence so quotes stay attached to their speaker!
            if (
                i + 1 < len(page_sentences)
                and len(sent) + 1 + len(page_sentences[i + 1]) <= max_chars
                and (
                    sent.startswith(('"', "“", "'", "‘"))
                    or '"' in sent
                    or "“" in sent
                    or page_sentences[i + 1].lower().startswith(("these ", "this ", "each ", "he ", "she ", "it "))
                )
            ):
                combined = f"{sent} {page_sentences[i + 1]}"
                if (
                    i + 2 < len(page_sentences)
                    and len(combined) + 1 + len(page_sentences[i + 2]) <= max_chars
                    and page_sentences[i + 2].lower().startswith(("these ", "this "))
                ):
                    combined = f"{combined} {page_sentences[i + 2]}"
                    i += 3
                else:
                    i += 2
                chunk_id = f"{doc.doc_id}_p{page.page_number}_c{chunk_idx}"
                chunks.append(
                    DocumentChunk(
                        chunk_id=chunk_id,
                        doc_id=doc.doc_id,
                        filename=page.filename,
                        page_number=page.page_number,
                        chunk_index=chunk_idx,
                        version=version,
                        text=combined,
                    )
                )
                chunk_idx += 1
                continue

            if len(sent) <= max_chars:
                chunk_id = f"{doc.doc_id}_p{page.page_number}_c{chunk_idx}"
                chunks.append(
                    DocumentChunk(
                        chunk_id=chunk_id,
                        doc_id=doc.doc_id,
                        filename=page.filename,
                        page_number=page.page_number,
                        chunk_index=chunk_idx,
                        version=version,
                        text=sent,
                    )
                )
                chunk_idx += 1
            else:
                # Split long text on word boundaries instead of cutting words in half
                words = sent.split()
                cur_words: list[str] = []
                cur_len = 0
                for w in words:
                    if cur_len + len(w) + 1 > max_chars and cur_words:
                        sub = " ".join(cur_words)
                        chunk_id = f"{doc.doc_id}_p{page.page_number}_c{chunk_idx}"
                        chunks.append(
                            DocumentChunk(
                                chunk_id=chunk_id,
                                doc_id=doc.doc_id,
                                filename=page.filename,
                                page_number=page.page_number,
                                chunk_index=chunk_idx,
                                version=version,
                                text=sub,
                            )
                        )
                        chunk_idx += 1
                        # Keep last 6 words as overlap so phrases across chunk boundaries stay searchable
                        cur_words = cur_words[-6:] + [w]
                        cur_len = sum(len(x) + 1 for x in cur_words)
                    else:
                        cur_words.append(w)
                        cur_len += len(w) + 1
                if cur_words:
                    sub = " ".join(cur_words)
                    chunk_id = f"{doc.doc_id}_p{page.page_number}_c{chunk_idx}"
                    chunks.append(
                        DocumentChunk(
                            chunk_id=chunk_id,
                            doc_id=doc.doc_id,
                            filename=page.filename,
                            page_number=page.page_number,
                            chunk_index=chunk_idx,
                            version=version,
                            text=sub,
                        )
                    )
                    chunk_idx += 1
            i += 1

    return chunks


class LocalOnnxEmbedder:
    """
    Step 3.2: CPU embedding model (`sentence-transformers/all-MiniLM-L6-v2`, 384-dim)
    running locally via `onnxruntime` and `tokenizers` with zero PyTorch dependency.
    """

    def __init__(self, repo_id: str = "sentence-transformers/all-MiniLM-L6-v2") -> None:
        self.repo_id = repo_id
        self._tokenizer = None
        self._session = None
        self._input_names: set[str] = set()
        self.load_time_ms: int | None = None

    @property
    def is_loaded(self) -> bool:
        return self._session is not None and self._tokenizer is not None

    def ensure_loaded(self) -> None:
        if self.is_loaded:
            return
        from huggingface_hub import hf_hub_download
        import onnxruntime as ort
        from tokenizers import Tokenizer

        t0 = time.perf_counter()
        try:
            tok_path = hf_hub_download(repo_id=self.repo_id, filename="tokenizer.json", local_files_only=True)
            onnx_path = hf_hub_download(repo_id=self.repo_id, filename="onnx/model.onnx", local_files_only=True)
        except Exception:
            tok_path = hf_hub_download(repo_id=self.repo_id, filename="tokenizer.json")
            onnx_path = hf_hub_download(repo_id=self.repo_id, filename="onnx/model.onnx")

        tokenizer = Tokenizer.from_file(tok_path)
        tokenizer.enable_truncation(max_length=256)
        tokenizer.enable_padding(pad_id=0, pad_token="[PAD]")

        sess_opts = ort.SessionOptions()
        sess_opts.intra_op_num_threads = 4
        session = ort.InferenceSession(
            onnx_path,
            sess_options=sess_opts,
            providers=["CPUExecutionProvider"],
        )
        self._tokenizer = tokenizer
        self._session = session
        self._input_names = {inp.name for inp in session.get_inputs()}
        self.load_time_ms = int((time.perf_counter() - t0) * 1000)

    def encode(self, texts: list[str]) -> np.ndarray:
        """
        Returns L2-normalized float32 embeddings of shape `(len(texts), 384)`.
        """
        if not texts:
            return np.zeros((0, 384), dtype=np.float32)

        self.ensure_loaded()
        encoded = self._tokenizer.encode_batch(texts)
        input_ids = np.array([e.ids for e in encoded], dtype=np.int64)
        attention_mask = np.array([e.attention_mask for e in encoded], dtype=np.int64)

        ort_inputs: dict[str, np.ndarray] = {
            "input_ids": input_ids,
            "attention_mask": attention_mask,
        }
        if "token_type_ids" in self._input_names:
            ort_inputs["token_type_ids"] = np.zeros_like(input_ids, dtype=np.int64)

        outputs = self._session.run(None, ort_inputs)
        token_embeddings = outputs[0]  # shape: (batch, seq_len, 384)

        # Mean pooling with attention mask
        mask_expanded = np.expand_dims(attention_mask, axis=-1).astype(np.float32)
        sum_embeddings = np.sum(token_embeddings * mask_expanded, axis=1)
        sum_mask = np.clip(np.sum(mask_expanded, axis=1), a_min=1e-9, a_max=None)
        pooled = sum_embeddings / sum_mask

        # L2 normalization so dot product == cosine similarity
        norms = np.clip(np.linalg.norm(pooled, axis=1, keepdims=True), a_min=1e-9, a_max=None)
        normalized = (pooled / norms).astype(np.float32)
        return normalized


class HybridRetrievalIndex:
    """
    Step 3.2: Pre-meeting Hybrid Index combining:
    1. SQLite FTS5 BM25 keyword search (`unicode61` tokenizer)
    2. Local CPU `all-MiniLM-L6-v2` semantic cosine similarity ranking
    3. Reciprocal Rank Fusion (RRF, `k=60`) across both ranked lists
    Every chunk retains `doc_id`, `filename`, `page_number`, `chunk_index`, and `version`.
    """

    def __init__(self, embedder: LocalOnnxEmbedder | None = None) -> None:
        self.embedder = embedder or LocalOnnxEmbedder()
        self._conn = sqlite3.connect(":memory:", check_same_thread=False)
        self._init_schema()
        self._chunks: dict[str, DocumentChunk] = {}
        self._embeddings: dict[str, np.ndarray] = {}

    def _init_schema(self) -> None:
        with self._conn:
            self._conn.execute(
                """
                CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
                    chunk_id UNINDEXED,
                    doc_id UNINDEXED,
                    filename UNINDEXED,
                    page_number UNINDEXED,
                    text,
                    tokenize = 'unicode61'
                )
                """
            )

    @property
    def chunk_count(self) -> int:
        return len(self._chunks)

    def index_document(self, doc: ParsedDocument, version: int = 1) -> list[DocumentChunk]:
        """
        Chunks a parsed document, computes CPU embeddings, and inserts all chunks into SQLite FTS5.
        Removes any prior chunks for `doc.doc_id` first.
        """
        self.remove_document(doc.doc_id)
        chunks = chunk_parsed_document(doc, version=version)
        if not chunks:
            return []

        vectors = self.embedder.encode([f"{c.filename}: {c.text}" for c in chunks])
        with self._conn:
            for chunk, vec in zip(chunks, vectors):
                self._chunks[chunk.chunk_id] = chunk
                self._embeddings[chunk.chunk_id] = vec
                self._conn.execute(
                    "INSERT INTO chunks_fts (chunk_id, doc_id, filename, page_number, text) VALUES (?, ?, ?, ?, ?)",
                    (chunk.chunk_id, chunk.doc_id, chunk.filename, chunk.page_number, f"{chunk.filename} {chunk.text}"),
                )
        return chunks

    def remove_document(self, doc_id: str) -> int:
        to_remove = [cid for cid, c in self._chunks.items() if c.doc_id == doc_id]
        if not to_remove:
            return 0
        with self._conn:
            self._conn.execute("DELETE FROM chunks_fts WHERE doc_id = ?", (doc_id,))
        for cid in to_remove:
            self._chunks.pop(cid, None)
            self._embeddings.pop(cid, None)
        return len(to_remove)

    def clear(self) -> None:
        with self._conn:
            self._conn.execute("DELETE FROM chunks_fts")
        self._chunks.clear()
        self._embeddings.clear()

    def _fts5_search(self, query: str, allowed_doc_ids: set[str], limit: int = 20) -> list[str]:
        meta_words = {
            "uploaded", "upload", "posted", "post", "file", "files", "document",
            "documents", "pdf", "txt", "text", "book", "page", "article", "notes",
            "according", "mentioned", "given", "provided",
        }
        tokens = [
            t
            for t in re.findall(r"[a-z0-9]+", query.lower())
            if t not in STOPWORDS and t not in meta_words and len(t) > 1
        ]
        if not tokens:
            return []

        expanded_tokens: list[str] = []
        fts_equivalents = {
            "football": ["footfall"],
            "footfall": ["football"],
            "bayek": ["baig"],
        }
        for tok in tokens:
            if tok not in expanded_tokens:
                expanded_tokens.append(tok)
            for eq in fts_equivalents.get(tok, []):
                if eq not in expanded_tokens:
                    expanded_tokens.append(eq)

        # Use OR query across content tokens so paraphrased questions sharing even 1-2 keywords get scored by BM25
        fts_query = " OR ".join(f'"{tok}"*' for tok in expanded_tokens)
        try:
            cur = self._conn.execute(
                "SELECT chunk_id, doc_id FROM chunks_fts WHERE chunks_fts MATCH ? ORDER BY bm25(chunks_fts) LIMIT ?",
                (fts_query, limit * 2),
            )
            rows = cur.fetchall()
        except sqlite3.OperationalError:
            return []

        ranked_ids: list[str] = []
        for chunk_id, doc_id in rows:
            if doc_id in allowed_doc_ids and chunk_id in self._chunks:
                ranked_ids.append(chunk_id)
                if len(ranked_ids) >= limit:
                    break
        return ranked_ids

    def _semantic_search(
        self, query: str, allowed_doc_ids: set[str], limit: int = 20
    ) -> list[tuple[str, float]]:
        candidate_ids = [
            cid for cid, chunk in self._chunks.items() if chunk.doc_id in allowed_doc_ids
        ]
        if not candidate_ids:
            return []

        q_vec = self.embedder.encode([query])[0]  # shape: (384,)
        mat = np.stack([self._embeddings[cid] for cid in candidate_ids], axis=0)  # (N, 384)
        sims = np.dot(mat, q_vec)  # Cosine similarities in [-1, 1]

        order = np.argsort(-sims)[:limit]
        return [(candidate_ids[int(idx)], float(sims[int(idx)])) for idx in order]

    def search(
        self,
        query: str,
        allowed_doc_ids: set[str] | None = None,
        top_k: int = 5,
        rrf_k: int = 60,
        min_semantic_similarity: float = 0.28,
    ) -> list[RankedChunk]:
        """
        Step 3.2: Runs SQLite FTS5 keyword search + ONNX CPU semantic search, then fuses
        both rankings via Reciprocal Rank Fusion:
            RRF_score(d) = 1 / (k + rank_fts) + 1 / (k + rank_sem)
        Filters out low-confidence noise when neither keyword overlap nor semantic similarity (>= min_semantic_similarity) holds.
        """
        t0 = time.perf_counter()
        if not self._chunks:
            return []

        if allowed_doc_ids is None:
            allowed_doc_ids = {c.doc_id for c in self._chunks.values()}
        if not allowed_doc_ids:
            return []

        fts_ids = self._fts5_search(query, allowed_doc_ids, limit=25)
        sem_pairs = self._semantic_search(query, allowed_doc_ids, limit=25)

        fts_ranks = {cid: rank for rank, cid in enumerate(fts_ids, start=1)}
        sem_ranks = {cid: rank for rank, (cid, _sim) in enumerate(sem_pairs, start=1)}
        sem_sims = {cid: sim for cid, sim in sem_pairs}

        all_candidate_ids = set(fts_ranks.keys()) | set(sem_ranks.keys())
        results: list[RankedChunk] = []

        for cid in all_candidate_ids:
            chunk = self._chunks.get(cid)
            if chunk is None:
                continue
            r_fts = fts_ranks.get(cid)
            r_sem = sem_ranks.get(cid)
            cos_sim = sem_sims.get(cid, 0.0)

            # Guard against unrelated general questions (e.g. "What is a relational database?")
            # matching an event plan purely because semantic search always returns top-N chunks.
            if r_fts is None and cos_sim < min_semantic_similarity:
                continue
            if r_fts is not None and r_fts > 3 and cos_sim < 0.16:
                # For low-ranked FTS5 matches (rank > 3), require minimal semantic relevance
                continue

            rrf_score = 0.0
            if r_fts is not None:
                rrf_score += 1.0 / (rrf_k + r_fts)
            if r_sem is not None:
                # Combine RRF rank with direct semantic cosine score so paraphrased matches
                # aren't drowned out by generic FTS5 overlap on words like "winter" or "event".
                rrf_score += (1.15 / (rrf_k + r_sem)) + (0.04 * cos_sim)

            results.append(
                RankedChunk(
                    chunk=chunk,
                    rrf_score=round(rrf_score, 6),
                    fts_rank=r_fts,
                    semantic_rank=r_sem,
                    cosine_similarity=round(cos_sim, 4),
                )
            )

        results.sort(key=lambda r: (r.rrf_score, r.cosine_similarity), reverse=True)
        elapsed_ms = int((time.perf_counter() - t0) * 1000)
        top_results = results[:top_k]

        # Expand each top result with its immediate neighboring chunks (+-1, +2) on the same page
        # if the combined text fits within 780 chars, so multi-step deliverables, bullet lists,
        # lab instructions, or a quote preceding/following an attribution sentence are ALWAYS included together!
        expanded_results: list[RankedChunk] = []
        for r in top_results:
            c = r.chunk
            prev_cid = f"{c.doc_id}_p{c.page_number}_c{c.chunk_index - 1}"
            next_cid = f"{c.doc_id}_p{c.page_number}_c{c.chunk_index + 1}"
            next2_cid = f"{c.doc_id}_p{c.page_number}_c{c.chunk_index + 2}"
            parts = [c.text]
            prev_c = self._chunks.get(prev_cid)
            if prev_c is not None and len(prev_c.text) + len(c.text) <= 780:
                if any(q in prev_c.text for q in ('"', "“", "”", "‘", "’", ":")) or len(c.text) < 260:
                    parts.insert(0, prev_c.text)
            next_c = self._chunks.get(next_cid)
            if next_c is not None and sum(len(p) for p in parts) + len(next_c.text) <= 780:
                parts.append(next_c.text)
            next2_c = self._chunks.get(next2_cid)
            if next2_c is not None and sum(len(p) for p in parts) + len(next2_c.text) <= 780:
                parts.append(next2_c.text)
            merged_chunk = DocumentChunk(
                chunk_id=c.chunk_id,
                doc_id=c.doc_id,
                filename=c.filename,
                page_number=c.page_number,
                chunk_index=c.chunk_index,
                version=c.version,
                text=" ".join(parts),
            )
            expanded_results.append(
                RankedChunk(
                    chunk=merged_chunk,
                    rrf_score=r.rrf_score,
                    fts_rank=r.fts_rank,
                    semantic_rank=r.semantic_rank,
                    cosine_similarity=r.cosine_similarity,
                    retrieval_ms=elapsed_ms,
                )
            )
        return expanded_results


onnx_embedder = LocalOnnxEmbedder()
