"""Local speech-to-text using faster-whisper with explicit language selection."""
from __future__ import annotations

import asyncio
import tempfile
import threading
import time
from pathlib import Path
from typing import Optional

from faster_whisper import WhisperModel

from app.core.config import (
    STT_MODEL,
    STT_DEVICE,
    STT_COMPUTE_TYPE,
    STT_BEAM_SIZE,
    STT_CPU_THREADS,
    VOICE_MAX_UPLOAD_BYTES,
)

_model: Optional[WhisperModel] = None
_model_lock = threading.Lock()
SUPPORTED_LANGUAGES = {"en", "hi", "te"}


def _get_model() -> WhisperModel:
    """Load the Whisper model once and reuse it."""
    global _model
    if _model is None:
        with _model_lock:
            if _model is None:
                _model = WhisperModel(
                    STT_MODEL,
                    device=STT_DEVICE,
                    compute_type=STT_COMPUTE_TYPE,
                    cpu_threads=STT_CPU_THREADS,
                )
    return _model


def _transcribe_sync(data: bytes, filename: str, requested_language: str) -> dict:
    suffix = Path(filename or "audio.webm").suffix.lower()
    supported_formats = {
        ".webm", ".wav", ".mp3", ".m4a", ".mp4", ".ogg", ".flac", ".mpeg"
    }
    if suffix not in supported_formats:
        raise ValueError(
            "Unsupported audio format. Please upload WAV, MP3, M4A, WEBM, OGG, or FLAC."
        )

    language = None if requested_language == "auto" else requested_language
    temp_path = None
    started = time.perf_counter()
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_audio:
            temp_audio.write(data)
            temp_path = temp_audio.name

        segments, info = _get_model().transcribe(
            temp_path,
            language=language,
            task="transcribe",
            beam_size=STT_BEAM_SIZE,
            vad_filter=True,
            condition_on_previous_text=False,
        )
        segment_list = list(segments)
        transcript = " ".join(segment.text.strip() for segment in segment_list).strip()
        if not transcript:
            raise ValueError("No speech was recognized. Please speak clearly and try again.")

        audio_duration = getattr(info, "duration", None)
        detected_language = getattr(info, "language", None)
        return {
            "transcript": transcript,
            "input_mode": "voice",
            "status": "success",
            "duration_sec": round(float(audio_duration), 3) if audio_duration is not None else None,
            "processing_time_sec": round(time.perf_counter() - started, 3),
            "language": detected_language,
            "requested_language": requested_language,
            "language_probability": getattr(info, "language_probability", None),
            "model": STT_MODEL,
            "stt_provider": "local_faster_whisper",
            "confidence": None,
        }
    finally:
        if temp_path:
            Path(temp_path).unlink(missing_ok=True)


async def transcribe_audio(
    data: bytes,
    filename: str = "audio.webm",
    language: str = "en",
) -> dict:
    if not data:
        raise ValueError("The uploaded audio is empty. Please record or choose another file.")
    if len(data) > VOICE_MAX_UPLOAD_BYTES:
        raise ValueError(
            "Audio file is too large. Maximum upload size is "
            f"{VOICE_MAX_UPLOAD_BYTES // (1024 * 1024)} MB."
        )

    requested_language = (language or "en").strip().lower()
    if requested_language not in SUPPORTED_LANGUAGES | {"auto"}:
        raise ValueError("Unsupported language. Choose English, Hindi, Telugu, or Auto.")

    try:
        return await asyncio.to_thread(
            _transcribe_sync, data, filename, requested_language
        )
    except ValueError:
        raise
    except Exception as exc:
        raise RuntimeError(
            "Local faster-whisper transcription failed: "
            f"{type(exc).__name__}: {str(exc)[:300]}"
        ) from exc
