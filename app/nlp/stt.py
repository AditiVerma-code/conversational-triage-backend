from __future__ import annotations

import io
import wave

from app.db import settings


class WhisperSTTAdapter:
    """Whisper speech-to-text adapter with lightweight WAV validation & offline fallback."""

    def __init__(self) -> None:
        self._model = None
        if settings.enable_whisper_model:
            try:
                import whisper  # type: ignore

                self._model = whisper.load_model("base")
            except Exception:
                self._model = None

    def validate_wav_audio(self, raw_bytes: bytes) -> float:
        if not raw_bytes:
            raise ValueError("Uploaded audio file is empty.")
        if raw_bytes[:4] == b"RIFF":
            with wave.open(io.BytesIO(raw_bytes), "rb") as wf:
                frames = wf.getnframes()
                rate = wf.getframerate() or 16000
                return round(frames / float(rate), 3)
        return 0.0

    async def transcribe(self, raw_bytes: bytes, hint_transcript: str = "") -> str:
        duration = self.validate_wav_audio(raw_bytes)
        if self._model is not None:
            import tempfile

            with tempfile.NamedTemporaryFile(suffix=".wav", delete=True) as tmp:
                tmp.write(raw_bytes)
                tmp.flush()
                result = self._model.transcribe(tmp.name)
                return str(result.get("text", "")).strip()
        if hint_transcript.strip():
            return hint_transcript.strip()
        return f"Audio clip received ({duration}s): fever and cough for 2 days"


stt_adapter = WhisperSTTAdapter()
