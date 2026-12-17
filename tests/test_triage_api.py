from __future__ import annotations

import io
import wave

from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

import app.db as db_mod
from app.db import Base, build_engine
from app.main import app


def _make_client(tmp_path) -> TestClient:
    engine = build_engine(f"sqlite:///{tmp_path / 'triage_test.db'}")
    db_mod.engine = engine
    db_mod.SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        s = db_mod.SessionLocal()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[db_mod.get_db] = override_get_db
    return TestClient(app)


def _dummy_wav_bytes() -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(b"\x00\x00" * 1600)
    return buf.getvalue()


def test_multiturn_audio_and_text_triage_workflow(tmp_path) -> None:
    client = _make_client(tmp_path)
    s_resp = client.post("/api/v1/sessions", json={"language": "en"})
    assert s_resp.status_code == 201
    sid = s_resp.json()["session_id"]

    # Turn 1: Audio intake without duration -> triggers low-literacy duration prompt
    t1 = client.post(
        f"/api/v1/sessions/{sid}/audio",
        files={"file": ("voice.wav", _dummy_wav_bytes(), "audio/wav")},
        data={"hint_transcript": "I have fever and sore throat"},
    )
    assert t1.status_code == 200
    assert t1.json()["stage"] == "DURATION_CLARIFICATION"
    assert set(t1.json()["triage"]["symptoms"]) >= {"fever", "sore throat"}

    # Turn 2: Provide duration -> advances to confirmation
    t2 = client.post(f"/api/v1/sessions/{sid}/turn", json={"text": "for 3 days"})
    assert t2.status_code == 200
    assert t2.json()["stage"] == "CONFIRMATION_TRIAGE"
    assert t2.json()["triage"]["duration_text"] == "3 days"

    # Turn 3: Confirm -> completes & persists JSON extraction
    t3 = client.post(f"/api/v1/sessions/{sid}/turn", json={"text": "yes confirm"})
    assert t3.status_code == 200
    assert t3.json()["completed"] is True

    state = client.get(f"/api/v1/sessions/{sid}")
    assert state.status_code == 200
    assert state.json()["turn_count"] == 3
    assert state.json()["extraction"]["intent"] == "symptom_triage"
