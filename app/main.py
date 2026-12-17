from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.db import Base, engine, get_db
from app.models import IntakeSession
from app.nlp.stt import stt_adapter
from app.schemas import SessionCreateIn, TextTurnIn, TurnResponse
from app.services.session_manager import process_session_turn


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Conversational Triage Backend",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "conversational-triage-backend"}


@app.post("/api/v1/sessions", status_code=201)
async def create_session(
    body: SessionCreateIn, db: Session = Depends(get_db)
) -> dict[str, str]:
    sid = f"sess_{uuid.uuid4().hex[:10]}"
    sess = IntakeSession(id=sid, language=body.language)
    db.add(sess)
    db.commit()
    return {
        "session_id": sid,
        "stage": sess.current_stage,
        "greeting": "Hello! Tell me how you are feeling today.",
    }


@app.post("/api/v1/sessions/{session_id}/turn", response_model=TurnResponse)
async def submit_text_turn(
    session_id: str, body: TextTurnIn, db: Session = Depends(get_db)
) -> TurnResponse:
    sess = db.get(IntakeSession, session_id)
    if not sess:
        raise HTTPException(status_code=404, detail="Session not found")
    return process_session_turn(db, sess, body.text, input_mode="text")


@app.post("/api/v1/sessions/{session_id}/audio", response_model=TurnResponse)
async def submit_audio_turn(
    session_id: str,
    file: UploadFile = File(...),
    hint_transcript: Optional[str] = Form(default=""),
    db: Session = Depends(get_db),
) -> TurnResponse:
    sess = db.get(IntakeSession, session_id)
    if not sess:
        raise HTTPException(status_code=404, detail="Session not found")
    raw = await file.read()
    try:
        transcript = await stt_adapter.transcribe(raw, hint_transcript=hint_transcript or "")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return process_session_turn(db, sess, transcript, input_mode="audio")


@app.get("/api/v1/sessions/{session_id}")
async def get_session_state(session_id: str, db: Session = Depends(get_db)) -> dict:
    sess = db.get(IntakeSession, session_id)
    if not sess:
        raise HTTPException(status_code=404, detail="Session not found")
    return {
        "session_id": sess.id,
        "stage": sess.current_stage,
        "completed": sess.completed,
        "turn_count": len(sess.turns),
        "extraction": sess.extraction.structured_json if sess.extraction else None,
    }
