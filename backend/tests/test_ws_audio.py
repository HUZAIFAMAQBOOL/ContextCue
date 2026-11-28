import struct
from fastapi.testclient import TestClient
from backend.app.config import settings
from backend.app.main import app

client = TestClient(app)


def test_websocket_audio_stream_counts_frames_and_duration() -> None:
    # 1. Create a session via POST /sessions
    res = client.post(
        "/sessions",
        headers={"X-Session-Token": settings.session_token},
        json={"policy": "automatic"},
    )
    assert res.status_code == 200
    session_id = res.json()["session_id"]

    # 2. Connect to WS /sessions/{session_id}/stream and send 5 frames (1.0s of 16 kHz audio)
    with client.websocket_connect(
        f"/sessions/{session_id}/stream?token={settings.session_token}"
    ) as ws:
        initial = ws.receive_json()
        assert initial["type"] == "status"
        assert initial["state"] == "listening"

        # Each frame has 3200 Int16 samples = 200ms at 16000 Hz
        pcm_payload = b"\x00\x00" * 3200
        for seq in range(5):
            header = struct.pack("<II", seq, 16000)
            ws.send_bytes(header + pcm_payload)
            if seq == 0 or (seq + 1) % 5 == 0:
                evt = ws.receive_json()
                assert evt["type"] == "status"

    # 3. Verify backend recorded exact frame count (5) and duration (1.0 seconds)
    stats = client.get(
        f"/sessions/{session_id}",
        headers={"X-Session-Token": settings.session_token},
    ).json()
    assert stats["frames_received"] == 5
    assert stats["samples_received"] == 16000
    assert stats["duration_seconds"] == 1.0
    assert stats["seq_gaps"] == 0

    # 4. Verify wrong sample rate produces an error event
    with client.websocket_connect(
        f"/sessions/{session_id}/stream?token={settings.session_token}"
    ) as ws:
        _ = ws.receive_json()
        bad_header = struct.pack("<II", 5, 48000)
        ws.send_bytes(bad_header + b"\x00\x00" * 160)
        err_evt = ws.receive_json()
        assert err_evt["type"] == "error"
        assert "16000" in err_evt["message"]

    # 5. Clean up session
    del_res = client.delete(
        f"/sessions/{session_id}",
        headers={"X-Session-Token": settings.session_token},
    )
    assert del_res.status_code == 200
    assert del_res.json()["deleted"] is True
