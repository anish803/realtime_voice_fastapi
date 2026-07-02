from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import Interruption, TranscriptTurn, User, VoiceSession
from app.rate_limit import rate_limiter
from app.schemas import (
    InterruptionCreate,
    InterruptionRead,
    RealtimeSessionCreate,
    RealtimeSessionResponse,
    SessionEndResponse,
    TranscriptCreate,
    TranscriptRead,
    VoiceSessionRead,
)
from app.security import get_current_user
from app.services.openai_realtime import create_client_secret, hash_instructions

router = APIRouter(prefix="/realtime", tags=["realtime"])


def get_owned_session_or_404(db: Session, current_user: User, session_id: str) -> VoiceSession:
    voice_session = db.scalar(
        select(VoiceSession).where(
            VoiceSession.session_id == session_id,
            VoiceSession.user_id == current_user.id,
        )
    )
    if not voice_session:
        raise HTTPException(status_code=404, detail="Voice session not found")
    return voice_session


@router.post("/sessions", response_model=RealtimeSessionResponse, status_code=status.HTTP_201_CREATED)
async def create_realtime_session(
    payload: RealtimeSessionCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    settings = get_settings()
    rate_limiter.check(
        key=f"voice_session:{current_user.id}",
        limit=settings.voice_session_rate_limit,
        window_seconds=settings.voice_session_rate_window_seconds,
    )

    model = payload.model or settings.openai_realtime_model
    voice = payload.voice or settings.openai_realtime_voice
    language = payload.language
    instructions = payload.instructions or settings.openai_realtime_instructions

    openai_response = await create_client_secret(
        settings=settings,
        model=model,
        voice=voice,
        language=language,
        instructions=instructions,
    )

    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(hours=1)
    voice_session = VoiceSession(
        user_id=current_user.id,
        status="active",
        connection_mode=payload.connection_mode,
        model=model,
        voice=voice,
        language=language,
        instructions_hash=hash_instructions(instructions),
        openai_session_id=openai_response["openai_session_id"],
        client_secret_expires_at=openai_response["client_secret_expires_at"],
        expires_at=expires_at,
    )
    db.add(voice_session)
    db.commit()
    db.refresh(voice_session)

    return RealtimeSessionResponse(
        session_id=voice_session.session_id,
        status=voice_session.status,
        connection_mode=voice_session.connection_mode,
        model=voice_session.model,
        voice=voice_session.voice,
        language=voice_session.language,
        openai_session_id=voice_session.openai_session_id,
        client_secret=openai_response["client_secret"],
        expires_at=voice_session.expires_at,
        created_at=voice_session.created_at,
    )


@router.get("/sessions", response_model=list[VoiceSessionRead])
def list_realtime_sessions(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    return list(
        db.scalars(
            select(VoiceSession)
            .where(VoiceSession.user_id == current_user.id)
            .order_by(VoiceSession.created_at.desc())
            .limit(50)
        )
    )


@router.get("/sessions/{session_id}", response_model=VoiceSessionRead)
def get_realtime_session(
    session_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    return get_owned_session_or_404(db, current_user, session_id)


@router.post("/sessions/{session_id}/transcripts", response_model=TranscriptRead, status_code=status.HTTP_201_CREATED)
def save_transcript(
    session_id: str,
    payload: TranscriptCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    settings = get_settings()
    rate_limiter.check(
        key=f"transcript_write:{current_user.id}",
        limit=settings.transcript_write_rate_limit,
        window_seconds=settings.transcript_write_rate_window_seconds,
    )

    voice_session = get_owned_session_or_404(db, current_user, session_id)
    if voice_session.status != "active":
        raise HTTPException(status_code=409, detail="Cannot write transcript to non-active session")

    transcript = TranscriptTurn(
        session_id=voice_session.id,
        role=payload.role,
        text=payload.text,
        event_type=payload.event_type,
        item_id=payload.item_id,
        response_id=payload.response_id,
        is_final=payload.is_final,
    )
    db.add(transcript)
    db.commit()
    db.refresh(transcript)
    return transcript


@router.get("/sessions/{session_id}/transcripts", response_model=list[TranscriptRead])
def list_transcripts(
    session_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    voice_session = get_owned_session_or_404(db, current_user, session_id)
    return list(
        db.scalars(
            select(TranscriptTurn)
            .where(TranscriptTurn.session_id == voice_session.id)
            .order_by(TranscriptTurn.created_at.asc())
        )
    )


@router.post("/sessions/{session_id}/interruptions", response_model=InterruptionRead, status_code=status.HTTP_201_CREATED)
def record_interruption(
    session_id: str,
    payload: InterruptionCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    voice_session = get_owned_session_or_404(db, current_user, session_id)
    if voice_session.status != "active":
        raise HTTPException(status_code=409, detail="Cannot interrupt non-active session")

    interruption = Interruption(
        session_id=voice_session.id,
        reason=payload.reason,
        item_id=payload.item_id,
        response_id=payload.response_id,
        openai_event_id=payload.openai_event_id,
    )
    db.add(interruption)
    db.commit()
    db.refresh(interruption)
    return interruption


@router.post("/sessions/{session_id}/end", response_model=SessionEndResponse)
def end_realtime_session(
    session_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    voice_session = get_owned_session_or_404(db, current_user, session_id)
    now = datetime.now(timezone.utc)
    voice_session.status = "ended"
    voice_session.ended_at = now
    db.commit()
    db.refresh(voice_session)
    return SessionEndResponse(session_id=voice_session.session_id, status=voice_session.status, ended_at=now)
