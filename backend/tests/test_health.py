from fastapi.testclient import TestClient
from backend.app.config import settings
from backend.app.main import app

client = TestClient(app)


def test_health_endpoint_returns_ok_and_checks_token() -> None:
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["protocol_version"] == "1"
    assert body["status"] == "ok"
    assert body["provider_mode"] == "local"
    assert body["token_valid"] is False

    res_auth = client.get("/health", headers={"X-Session-Token": settings.session_token})
    assert res_auth.status_code == 200
    assert res_auth.json()["token_valid"] is True


def test_auth_verify_rejects_bad_token_and_accepts_valid_token() -> None:
    res_bad = client.get("/auth/verify", headers={"X-Session-Token": "wrong-token"})
    assert res_bad.status_code == 401

    res_good = client.get("/auth/verify", headers={"X-Session-Token": settings.session_token})
    assert res_good.status_code == 200
    assert res_good.json()["token_valid"] is True


def test_origin_enforcement_blocks_web_origins_and_allows_extension_origin() -> None:
    res_web = client.get("/health", headers={"Origin": "https://evil.example.com"})
    assert res_web.status_code == 403

    ext_origin = "chrome-extension://abcdefghijklmnopabcdefghijklmnop"
    res_ext = client.get("/health", headers={"Origin": ext_origin})
    assert res_ext.status_code == 200
    assert res_ext.headers.get("access-control-allow-origin") == ext_origin
