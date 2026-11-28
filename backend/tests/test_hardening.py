import pytest
from fastapi.testclient import TestClient
from backend.app.api.routes import ollama_provider
from backend.app.config import settings
from backend.app.main import app
from backend.app.providers.ollama_provider import LocalOllamaProvider
from backend.app.retrieval.store import document_store
from backend.app.sessions.manager import session_manager

client = TestClient(app)
AUTH = {"X-Session-Token": settings.session_token}


@pytest.fixture(autouse=True)
def isolated_store(monkeypatch):
    monkeypatch.setattr(document_store, "_persist", False)
    document_store.clear_all()
    yield
    document_store.clear_all()


def test_ws_normal_disconnect_runs_cleanup(monkeypatch) -> None:
    session_id = client.post("/sessions", headers=AUTH, json={"policy": "automatic"}).json()["session_id"]
    session = session_manager.get_session(session_id)
    calls = []
    monkeypatch.setattr(session.question_queue, "cancel_all", lambda: calls.append(1))
    with client.websocket_connect(f"/sessions/{session_id}/stream?token={settings.session_token}") as ws:
        ws.receive_json()
    assert calls, "cancel_all must run when the client disconnects"


def test_ws_stop_action_runs_cleanup_once_and_reports_stopped(monkeypatch) -> None:
    session_id = client.post("/sessions", headers=AUTH, json={"policy": "automatic"}).json()["session_id"]
    session = session_manager.get_session(session_id)
    calls = []
    monkeypatch.setattr(session.question_queue, "cancel_all", lambda: calls.append(1))
    with client.websocket_connect(f"/sessions/{session_id}/stream?token={settings.session_token}") as ws:
        ws.receive_json()
        ws.send_json({"type": "control", "action": "stop"})
        assert ws.receive_json()["state"] == "stopped"
    assert calls


def test_health_llm_ready_reflects_ollama(monkeypatch) -> None:
    async def ready_false() -> bool:
        return False

    async def ready_true() -> bool:
        return True

    monkeypatch.setattr(ollama_provider, "is_ready", ready_false)
    assert client.get("/health").json()["llm_ready"] is False
    monkeypatch.setattr(ollama_provider, "is_ready", ready_true)
    assert client.get("/health").json()["llm_ready"] is True


def _provider(model: str) -> LocalOllamaProvider:
    p = LocalOllamaProvider()
    p.model_name = model
    return p


def test_model_matches_exact_and_latest_normalization() -> None:
    assert _provider("qwen2.5:1.5b")._model_matches("qwen2.5:1.5b")
    assert _provider("llama3")._model_matches("llama3:latest")
    assert _provider("llama3:latest")._model_matches("llama3")


def test_model_matches_rejects_other_tag_of_same_family() -> None:
    assert not _provider("qwen2.5:1.5b")._model_matches("qwen2.5:7b")
    assert not _provider("llama3")._model_matches("llama3:8b")


def test_upload_over_limit_returns_413(monkeypatch) -> None:
    monkeypatch.setattr(settings, "MAX_UPLOAD_BYTES", 100)
    res = client.post(
        "/documents", headers=AUTH, files={"file": ("big.txt", b"a" * 101, "text/plain")}
    )
    assert res.status_code == 413


def test_upload_under_limit_still_works(monkeypatch) -> None:
    monkeypatch.setattr(settings, "MAX_UPLOAD_BYTES", 1000)
    res = client.post(
        "/documents",
        headers=AUTH,
        files={"file": ("small.txt", b"Hello world. This is a small note.", "text/plain")},
    )
    assert res.status_code == 200, res.text
