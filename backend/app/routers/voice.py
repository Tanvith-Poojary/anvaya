import sqlite3
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from ..database import get_db
from ..models import VoiceParseRequest, VoiceParseResponse
from ..parser import default_voice_parser
from ..services import execute_voice_query, list_known_beneficiaries
from ..transcriber import transcribe_audio_bytes

router = APIRouter(prefix="/api/voice", tags=["voice"])

MAX_AUDIO_BYTES = 15 * 1024 * 1024


@router.post("/transcribe")
async def transcribe_voice_audio(
    audio: UploadFile = File(...),
    language: str = Form("en-IN"),
):
    data = await audio.read()
    if not data:
        raise HTTPException(status_code=400, detail="No audio data received.")
    if len(data) > MAX_AUDIO_BYTES:
        raise HTTPException(status_code=413, detail="Audio recording is too large.")

    try:
        return transcribe_audio_bytes(
            audio_bytes=data,
            filename=audio.filename or "recording.webm",
            language=language,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Local transcription failed: {exc}",
        ) from exc


@router.post("/parse", response_model=VoiceParseResponse)
def parse_voice_input(
    payload: VoiceParseRequest,
    db: sqlite3.Connection = Depends(get_db),
):
    known = list_known_beneficiaries(db)
    parsed = default_voice_parser.parse(
        transcript=payload.transcript,
        language=payload.language,
        known_beneficiaries=known,
        recognition_confidence=payload.recognition_confidence,
        awaiting_confirmation=payload.awaiting_confirmation,
    )

    if parsed.intent.startswith("query_") or parsed.intent in {
        "voice_complete_followup",
        "voice_update_visit",
    }:
        target_name = None
        if parsed.query_result and isinstance(parsed.query_result, dict):
            target_name = parsed.query_result.get("target_name")
        spoken, query_data = execute_voice_query(
            db,
            intent=parsed.intent,
            target_name=target_name,
            language=payload.language,
        )
        parsed.spoken_reply = spoken
        parsed.query_result = query_data

    return parsed
