from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ConversationTurn, IntakeSession, TriageExtraction
from app.nlp.triage import triage_pipeline
from app.schemas import TurnResponse


def process_session_turn(
    db: Session, session: IntakeSession, transcript: str, input_mode: str
) -> TurnResponse:
    existing_turns = list(
        db.scalars(
            select(ConversationTurn)
            .where(ConversationTurn.session_id == session.id)
            .order_by(ConversationTurn.turn_index.asc())
        )
    )
    turn_idx = len(existing_turns) + 1
    combined_text = " ".join([t.transcript for t in existing_turns] + [transcript])
    triage = triage_pipeline.classify_and_extract(combined_text)

    if session.current_stage == "CONFIRMATION_TRIAGE" and any(
        w in transcript.lower() for w in ("yes", "confirm", "ok", "correct")
    ):
        session.current_stage = "COMPLETED"
        session.completed = True
        assistant_prompt = "Thank you. Your intake details are saved and a nurse will review them shortly."
    elif not triage.symptoms:
        session.current_stage = "GREETING_SYMPTOM_CHECK"
        assistant_prompt = "Please tell me in a few words what bothers you today, like fever, cough, or pain."
    elif not triage.duration_text:
        session.current_stage = "DURATION_CLARIFICATION"
        assistant_prompt = (
            f"I noted {', '.join(triage.symptoms)}. How many days have you had this?"
        )
    else:
        session.current_stage = "CONFIRMATION_TRIAGE"
        assistant_prompt = (
            f"Got it: {', '.join(triage.symptoms)} for {triage.duration_text} "
            f"(priority {triage.urgency_level}). Say YES to confirm."
        )

    db.add(
        ConversationTurn(
            session_id=session.id,
            turn_index=turn_idx,
            input_mode=input_mode,
            transcript=transcript,
            assistant_prompt=assistant_prompt,
        )
    )
    existing_ext = db.scalar(
        select(TriageExtraction).where(TriageExtraction.session_id == session.id)
    )
    if existing_ext:
        existing_ext.intent = triage.intent
        existing_ext.urgency_level = triage.urgency_level
        existing_ext.structured_json = triage.model_dump()
    else:
        db.add(
            TriageExtraction(
                session_id=session.id,
                intent=triage.intent,
                urgency_level=triage.urgency_level,
                structured_json=triage.model_dump(),
            )
        )
    db.add(session)
    db.commit()

    return TurnResponse(
        session_id=session.id,
        stage=session.current_stage,
        completed=session.completed,
        transcript=transcript,
        assistant_prompt=assistant_prompt,
        triage=triage,
    )
