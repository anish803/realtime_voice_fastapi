import uuid
from datetime import datetime, timezone
from enum import Enum

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class SessionStatus(str, Enum):
    active = "active"
    ended = "ended"
    expired = "expired"


class TranscriptRole(str, Enum):
    user = "user"
    assistant = "assistant"
    system = "system"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(150), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    sessions: Mapped[list["VoiceSession"]] = relationship(back_populates="user")


class VoiceSession(Base):
    __tablename__ = "voice_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[str] = mapped_column(String(36), unique=True, default=lambda: str(uuid.uuid4()), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    status: Mapped[str] = mapped_column(String(20), default=SessionStatus.active.value, index=True)
    connection_mode: Mapped[str] = mapped_column(String(20), default="webrtc")
    model: Mapped[str] = mapped_column(String(80), nullable=False)
    voice: Mapped[str] = mapped_column(String(80), nullable=False)
    language: Mapped[str | None] = mapped_column(String(20), nullable=True)
    instructions_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)

    openai_session_id: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    client_secret_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped[User] = relationship(back_populates="sessions")
    transcripts: Mapped[list["TranscriptTurn"]] = relationship(back_populates="session", cascade="all, delete-orphan")
    interruptions: Mapped[list["Interruption"]] = relationship(back_populates="session", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_voice_session_user_status", "user_id", "status"),
        Index("idx_voice_session_session_status", "session_id", "status"),
    )


class TranscriptTurn(Base):
    __tablename__ = "transcript_turns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("voice_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    event_type: Mapped[str | None] = mapped_column(String(120), nullable=True)
    item_id: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    response_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_final: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    session: Mapped[VoiceSession] = relationship(back_populates="transcripts")

    __table_args__ = (
        Index("idx_transcript_session_created", "session_id", "created_at"),
    )


class Interruption(Base):
    __tablename__ = "interruptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("voice_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    reason: Mapped[str] = mapped_column(String(120), default="manual")
    item_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    response_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    openai_event_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    session: Mapped[VoiceSession] = relationship(back_populates="interruptions")

    __table_args__ = (
        Index("idx_interrupt_session_created", "session_id", "created_at"),
    )
