CREATE TABLE IF NOT EXISTS intake_sessions (
    id VARCHAR(64) PRIMARY KEY,
    language VARCHAR(16) NOT NULL DEFAULT 'en',
    current_stage VARCHAR(32) NOT NULL DEFAULT 'GREETING_SYMPTOM_CHECK',
    completed BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS conversation_turns (
    id SERIAL PRIMARY KEY,
    session_id VARCHAR(64) NOT NULL REFERENCES intake_sessions(id) ON DELETE CASCADE,
    turn_index INTEGER NOT NULL,
    input_mode VARCHAR(16) NOT NULL CHECK (input_mode IN ('audio', 'text')),
    transcript TEXT NOT NULL,
    assistant_prompt TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS triage_extractions (
    id SERIAL PRIMARY KEY,
    session_id VARCHAR(64) UNIQUE NOT NULL REFERENCES intake_sessions(id) ON DELETE CASCADE,
    intent VARCHAR(64) NOT NULL,
    urgency_level VARCHAR(24) NOT NULL CHECK (urgency_level IN ('LOW', 'MODERATE', 'URGENT')),
    structured_json JSONB NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
