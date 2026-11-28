from pathlib import Path
from fastapi import APIRouter, File, Header, HTTPException, UploadFile, status
from pydantic import BaseModel
from backend.app.audio.stt import stt_engine
from backend.app.config import settings
from backend.app.providers.ollama_provider import ollama_provider
from backend.app.retrieval.parser import find_best_passage_in_doc, parse_pdf_file
from backend.app.retrieval.routing import (
    ABSTAIN_MESSAGE,
    execute_routed_question,
    normalize_policy,
)
from backend.app.retrieval.store import document_store
from backend.app.sessions.manager import session_manager

router = APIRouter()
DEMO_PDF_PATH = Path(__file__).resolve().parents[3] / "demo-data" / "winter_event_plan.pdf"


class CreateSessionRequest(BaseModel):
    policy: str = "automatic"
    collection_id: str | None = None
    provider: str = "local"


class UpdateSessionPolicyRequest(BaseModel):
    policy: str


class AskQuestionRequest(BaseModel):
    question: str
    policy: str = "automatic"
    recent_context: list[str] | None = None


class SelectDocumentRequest(BaseModel):
    selected: bool


def verify_session_token(x_session_token: str | None = Header(default=None)) -> str:
    if not x_session_token or x_session_token != settings.session_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-Session-Token. Copy the token printed in your backend terminal.",
        )
    return x_session_token


@router.get("/health")
async def get_health(x_session_token: str | None = Header(default=None)) -> dict:
    token_valid = bool(x_session_token and x_session_token == settings.session_token)
    return {
        "protocol_version": "1",
        "status": "ok",
        "provider_mode": settings.answer_provider,
        "stt_ready": stt_engine.is_ready,
        "llm_ready": await ollama_provider.is_ready(),
        "llm_model": ollama_provider.model_name,
        "index_ready": document_store.index_ready or DEMO_PDF_PATH.exists(),
        "document_count": len(document_store.list_documents()),
        "selected_document_count": len(document_store.get_selected_documents()),
        "token_valid": token_valid,
    }


@router.get("/documents")
async def list_documents(x_session_token: str | None = Header(default=None)) -> dict:
    verify_session_token(x_session_token)
    docs = document_store.list_documents()
    return {
        "protocol_version": "1",
        "collection_version": document_store.collection_version,
        "index_ready": document_store.index_ready,
        "documents": docs,
    }


@router.post("/documents")
async def upload_document(
    file: UploadFile = File(...),
    x_session_token: str | None = Header(default=None),
) -> dict:
    verify_session_token(x_session_token)
    filename = file.filename or ""
    limit = settings.MAX_UPLOAD_BYTES
    raw_bytes = await file.read(limit + 1)
    if len(raw_bytes) > limit:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum upload size is {limit} bytes.",
        )
    try:
        record = document_store.upload_document(filename=filename, raw_bytes=raw_bytes, selected=True)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "protocol_version": "1",
        "collection_version": document_store.collection_version,
        "document": record.to_metadata_dict(),
    }


@router.patch("/documents/{doc_id}")
async def update_document_selection(
    doc_id: str,
    body: SelectDocumentRequest,
    x_session_token: str | None = Header(default=None),
) -> dict:
    verify_session_token(x_session_token)
    try:
        record = document_store.set_selected(doc_id=doc_id, selected=body.selected)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"Document '{doc_id}' not found.") from exc

    return {
        "protocol_version": "1",
        "collection_version": document_store.collection_version,
        "document": record.to_metadata_dict(),
    }


@router.delete("/documents/{doc_id}")
async def delete_document(
    doc_id: str,
    x_session_token: str | None = Header(default=None),
) -> dict:
    verify_session_token(x_session_token)
    deleted = document_store.delete_document(doc_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Document '{doc_id}' not found.")
    return {
        "protocol_version": "1",
        "doc_id": doc_id,
        "deleted": True,
        "collection_version": document_store.collection_version,
    }


@router.get("/auth/verify")
async def verify_auth(x_session_token: str | None = Header(default=None)) -> dict:
    verify_session_token(x_session_token)
    return {
        "protocol_version": "1",
        "status": "authenticated",
        "token_valid": True,
    }


@router.post("/sessions")
async def create_session(
    body: CreateSessionRequest | None = None,
    x_session_token: str | None = Header(default=None),
) -> dict:
    verify_session_token(x_session_token)
    req = body or CreateSessionRequest()
    try:
        clean_policy = normalize_policy(req.policy)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    session = session_manager.create_session(
        policy=clean_policy,
        collection_id=req.collection_id,
        provider=req.provider,
    )
    return {
        "protocol_version": "1",
        "session_id": session.session_id,
        "policy": session.policy,
        "provider": session.provider,
        "status": "listening",
    }


@router.patch("/sessions/{session_id}")
async def update_session_policy(
    session_id: str,
    body: UpdateSessionPolicyRequest,
    x_session_token: str | None = Header(default=None),
) -> dict:
    verify_session_token(x_session_token)
    try:
        clean_policy = normalize_policy(body.policy)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    try:
        session = session_manager.update_policy(session_id, clean_policy)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found") from exc
    return {
        "protocol_version": "1",
        "session_id": session.session_id,
        "policy": session.policy,
    }


@router.get("/sessions/{session_id}")
async def get_session_stats(
    session_id: str,
    x_session_token: str | None = Header(default=None),
) -> dict:
    verify_session_token(x_session_token)
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return {
        "protocol_version": "1",
        "session_id": session.session_id,
        "policy": session.policy,
        "frames_received": session.frames_received,
        "samples_received": session.samples_received,
        "duration_seconds": session.duration_seconds,
        "seq_gaps": session.seq_gaps,
        "utterances_transcribed": session.utterances_transcribed,
        "duplicates_suppressed": session.duplicates_suppressed,
        "questions_answered": session.questions_answered,
        "timing_records": session.timing_records,
    }


@router.delete("/sessions/{session_id}")
async def stop_session(
    session_id: str,
    x_session_token: str | None = Header(default=None),
) -> dict:
    verify_session_token(x_session_token)
    removed = session_manager.delete_session(session_id)
    return {
        "protocol_version": "1",
        "session_id": session_id,
        "deleted": removed,
    }


@router.post("/ask")
async def ask_typed_question(
    body: AskQuestionRequest,
    x_session_token: str | None = Header(default=None),
) -> dict:
    """
    Step 1.7, 1.8 & Step 3.4 endpoint:
    Supports `policy` in {"document_only", "general_only", "automatic"}.
    - `document_only`: searches selected documents (or fallback demo PDF if store is empty);
      abstains with "The provided material does not establish the answer." if unsupported.
    - `general_only`: uses local Ollama general knowledge only; never cites documents.
    - `automatic`: checks selected documents first (returning source_excerpt / document_answer),
      otherwise falls back to local Ollama general answer.
    """
    verify_session_token(x_session_token)
    question = body.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    try:
        clean_policy = normalize_policy(body.policy)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    # If no documents are in document_store yet and policy is automatic, check fallback demo PDF
    if clean_policy == "automatic" and not document_store.list_documents() and DEMO_PDF_PATH.exists():
        try:
            doc = parse_pdf_file(DEMO_PDF_PATH)
            match = find_best_passage_in_doc(doc, question)
            if match is not None:
                return {
                    "protocol_version": "1",
                    "provider_mode": "local",
                    "policy": clean_policy,
                    "mode": "source_excerpt",
                    "model": "pypdf-excerpt",
                    "placement": "cpu",
                    "question_text": question,
                    "text": match.text,
                    "sources": [
                        {
                            "doc_id": match.doc_id,
                            "filename": match.filename,
                            "page": match.page_number,
                            "excerpt": match.text,
                        }
                    ],
                    "generation_ms": 5,
                }
        except Exception:
            pass

    # Unified Step 3.4–3.7 router for automatic, document_only, and general_only
    try:
        routed = await execute_routed_question(
            question=question,
            policy=clean_policy,
            store=document_store,
            provider=ollama_provider,
            recent_context=body.recent_context,
        )
        runtime = await ollama_provider.get_runtime_info()
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Local Ollama model ({ollama_provider.model_name}) is not ready: {exc}",
        ) from exc

    return {
        "protocol_version": "1",
        "provider_mode": routed.provider_mode,
        "policy": routed.policy,
        "mode": routed.mode,
        "model": routed.model_name,
        "placement": runtime.get("placement", routed.device_hint),
        "question_text": question,
        "text": routed.text,
        "sources": routed.sources,
        "retrieval_ms": routed.retrieval_ms,
        "generation_ms": routed.generation_ms,
        "timings_ms": {
            "eos_wait": 0,
            "stt": 0,
            "queue_wait": 0,
            "retrieval": routed.retrieval_ms,
            "generation": routed.generation_ms,
            "display": 1,
        },
    }
