from __future__ import annotations

import re

from app.db import settings
from app.schemas import TriagePayload

SYMPTOM_LEXICON = [
    "fever",
    "cough",
    "headache",
    "chest pain",
    "shortness of breath",
    "sore throat",
    "nausea",
    "dizziness",
    "fatigue",
]

URGENT_SYMPTOMS = {"chest pain", "shortness of breath"}


class TriagePipeline:
    """Intent classification and symptom triage extractor (Hugging Face Transformers + deterministic fallback)."""

    def __init__(self) -> None:
        self._classifier = None
        if settings.enable_hf_transformers:
            try:
                from transformers import pipeline  # type: ignore

                self._classifier = pipeline("zero-shot-classification", model="facebook/bart-large-mnli")
            except Exception:
                self._classifier = None

    def classify_and_extract(self, combined_transcript: str) -> TriagePayload:
        low = combined_transcript.lower()
        symptoms = [s for s in SYMPTOM_LEXICON if s in low]

        if any(u in symptoms for u in URGENT_SYMPTOMS) or "severe" in low:
            urgency = "URGENT"
        elif len(symptoms) >= 2 or "fever" in symptoms:
            urgency = "MODERATE"
        else:
            urgency = "LOW"

        if self._classifier is not None:
            res = self._classifier(
                combined_transcript,
                candidate_labels=["symptom_triage", "appointment_booking", "medication_refill", "general_inquiry"],
            )
            intent = str(res["labels"][0])
        elif symptoms:
            intent = "symptom_triage"
        elif any(w in low for w in ("book", "appointment", "doctor", "visit")):
            intent = "appointment_booking"
        else:
            intent = "general_inquiry"

        dur_match = re.search(r"(\d+\s*(?:days?|weeks?|hours?|months?))", low)
        duration_text = dur_match.group(1) if dur_match else None
        clarification_needed = not bool(symptoms and duration_text)

        return TriagePayload(
            intent=intent,
            urgency_level=urgency,
            symptoms=symptoms,
            duration_text=duration_text,
            clarification_needed=clarification_needed,
        )


triage_pipeline = TriagePipeline()
