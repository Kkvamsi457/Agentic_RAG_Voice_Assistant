from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field, field_validator

from ... import auth
from ... import logging_service as logs
from ...voice.stt import transcribe_audio
from ...voice.tts import prepare_speech, sanitize_forced_speech, synthesize_speech
from ...core.config import VOICE_INPUT_ENABLED, VOICE_OUTPUT_ENABLED, VOICE_MAX_UPLOAD_BYTES

router = APIRouter(prefix="/api/voice", tags=["Voice I/O"])


class SpeakRequest(BaseModel):
    text: str = Field(min_length=1, max_length=20000)
    force: bool = False

    @field_validator("text")
    @classmethod
    def validate_text(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("Text cannot be empty or contain only spaces.")

        return value


@router.post("/transcribe")
async def transcribe(
    request: Request,
    audio: UploadFile = File(...),
    language: str = Form("en"),
    user=Depends(auth.current_user),
):
    if not VOICE_INPUT_ENABLED:
        raise HTTPException(status_code=403, detail="Voice input is disabled by server configuration.")

    filename = audio.filename or "audio.webm"
    content_type = (audio.content_type or "").lower()
    if not (content_type.startswith("audio/") or content_type in {"application/octet-stream", "video/webm"}):
        raise HTTPException(status_code=415, detail="Please upload a supported audio file.")

    data = await audio.read(VOICE_MAX_UPLOAD_BYTES + 1)
    await audio.close()
    if len(data) > VOICE_MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Audio file is too large. Maximum upload size is {VOICE_MAX_UPLOAD_BYTES // (1024 * 1024)} MB.",
        )

    try:
        result = await transcribe_audio(data, filename, language)
    except ValueError as exc:
        logs.log_event(
            "LOG.ATLAS.VOICE.STT.REJECTED",
            "Voice input could not be transcribed",
            actor=user,
            values={"input_mode": "voice", "status": "rejected", "reason": str(exc)},
            request=request,
        )
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        logs.log_error(
            "ERR.ATLAS.VOICE.STT.FAILED",
            "Speech transcription failed",
            actor=user,
            request=request,
            exc=exc,
            source_name="voice_stt",
        )
        raise HTTPException(status_code=503, detail="Speech transcription is temporarily unavailable.") from exc

    logs.log_event(
        "LOG.ATLAS.VOICE.STT.SUCCESS",
        "Voice input transcribed",
        actor=user,
        values={
            "input_mode": "voice",
            "transcript": result["transcript"],
            "stt_model": result.get("model"),
            "language": result.get("language"),
            "requested_language": result.get("requested_language"),
            "duration_sec": result.get("duration_sec"),
            "status": "success",
        },
        request=request,
    )
    return result


@router.post("/speak")
async def speak(req: SpeakRequest, request: Request, user=Depends(auth.current_user)):
    if not VOICE_OUTPUT_ENABLED:
        return {"spoken": False, "status": "text_only", "reason": "voice_output_disabled"}

    decision = prepare_speech(req.text)
    if req.force and not decision["should_speak"]:
        decision = {
            "should_speak": bool(req.text.strip()),
            "reason": "user_requested",
            "speech_text": sanitize_forced_speech(req.text),
        }

    if not decision["should_speak"]:
        logs.log_event(
            "LOG.ATLAS.VOICE.TTS.SKIPPED",
            "TTS skipped by suitability filter",
            actor=user,
            values={"tts_status": "text_only", "reason": decision["reason"]},
            request=request,
        )
        return {"spoken": False, "status": "text_only", "reason": decision["reason"]}

    try:
        audio_data = await synthesize_speech(decision["speech_text"])
    except Exception as exc:
        logs.log_error(
            "ERR.ATLAS.VOICE.TTS.FAILED",
            "Speech synthesis failed",
            actor=user,
            request=request,
            exc=exc,
            source_name="voice_tts",
        )
        raise HTTPException(status_code=503, detail="Speech playback is temporarily unavailable.") from exc

    logs.log_event(
        "LOG.ATLAS.VOICE.TTS.SPOKEN",
        "Assistant response synthesized",
        actor=user,
        values={
            "tts_status": "spoken",
            "decision": decision["reason"],
            "spoken_characters": len(decision["speech_text"]),
        },
        request=request,
    )
    return Response(
        content=audio_data,
        media_type="audio/wav",
        headers={"X-TTS-Status": "spoken", "Cache-Control": "no-store"},
    )
