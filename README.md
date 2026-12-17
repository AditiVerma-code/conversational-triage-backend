<div align="center">

# 🎙️ Conversational Triage Backend — Voice & Multi-Turn Intake API

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Async%20REST-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Whisper](https://img.shields.io/badge/Whisper-Speech--to--Text-412991)](https://github.com/openai/whisper)
[![Transformers](https://img.shields.io/badge/Hugging%20Face-Transformers-FFD21E?logo=huggingface&logoColor=black)](https://huggingface.co/docs/transformers)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)

*Asynchronous RESTful backend powering voice-first, low-literacy conversational intake: **Whisper STT** audio transcription, multi-turn session state management, **Hugging Face Transformers** intent classification & symptom triage extraction, strict JSON schema validation, and **PostgreSQL** persistence.*

</div>

> **Clean-Room Portfolio Note:** This repository is a clean-room open-source implementation built from scratch using synthetic intake dialogues. It contains no proprietary employer code, credentials, or patient health records.

---

## 🏗️ Architecture

```mermaid
flowchart LR
    Client["Voice / Web Client<br/>(CORS Enabled)"] -->|Async Audio / Text Turn| API["FastAPI Async REST API<br/>(JSON Schema Validation)"]
    API -->|STT Transcription| Whisper["Whisper STT Adapter"]
    Whisper -->|Transcript| NLP["Transformers NLP Pipeline<br/>Intent & Symptom Triage"]
    NLP -->|Structured JSON| State["Multi-Turn Session<br/>State Machine"]
    State -->|Persist Session & Extraction| PG[("PostgreSQL<br/>sessions / turns / triage_json")]
```

---

## 🔄 Low-Literacy Multi-Turn Intake Flow

1. **`GREETING_SYMPTOM_CHECK`**: Captures primary concern via short audio clip or simple text.
2. **`DURATION_CLARIFICATION`**: If duration or severity is missing, prompts with plain-language yes/no or short choices.
3. **`CONFIRMATION_TRIAGE`**: Summarizes structured symptoms (`intent`, `symptoms`, `duration`, `urgency_level`) in plain language before committing the final validated JSON extraction.

---

## 📂 Project Structure

```text
conversational-triage-backend/
├── app/
│   ├── db.py                     # SQLAlchemy PostgreSQL / SQLite session manager
│   ├── models.py                 # IntakeSession, ConversationTurn, TriageExtraction
│   ├── schemas.py                # Strict Pydantic v2 JSON schemas
│   ├── nlp/
│   │   ├── stt.py                # Pluggable Whisper STT adapter + WAV validation
│   │   └── triage.py             # Hugging Face Transformers classifier + structured extractor
│   ├── services/session_manager.py # Multi-turn state transitions & intake prompt generator
│   └── main.py                   # Async FastAPI app with CORS & exception handling
├── database/schema.sql           # PostgreSQL relational schema
├── tests/test_triage_api.py      # Async multi-turn, audio upload, CORS & JSON persistence tests
├── docker-compose.yml
└── requirements.txt
```

---

## 🚀 Quickstart

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pytest -v
uvicorn app.main:app --reload
```
