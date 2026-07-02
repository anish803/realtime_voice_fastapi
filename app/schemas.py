from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=150)
    password: str = Field(min_length=8, max_length=128)


class UserRead(BaseModel):
    id: int
    username: str
    is_active: bool

    model_config = {"from_attributes": True}


class RealtimeSessionCreate(BaseModel):
    model: str | None = None
    voice: str | None = None
    language: str | None = "en"
    instructions: str | None = None
    connection_mode: Literal["webrtc"] = "webrtc"


class RealtimeClientSecretPayload(BaseModel):
    value: str
    expires_at: int | None = None


class RealtimeSessionResponse(BaseModel):
    session_id: str
    status: str
    connection_mode: str
    model: str
    voice: str
    language: str | None
    openai_session_id: str | None
    client_secret: RealtimeClientSecretPayload
    expires_at: datetime
    created_at: datetime


class VoiceSessionRead(BaseModel):
    session_id: str
    status: str
    connection_mode: str
    model: str
    voice: str
    language: str | None
    openai_session_id: str | None
    client_secret_expires_at: datetime | None
    expires_at: datetime
    created_at: datetime
    ended_at: datetime | None

    model_config = {"from_attributes": True}


class TranscriptCreate(BaseModel):
    role: Literal["user", "assistant", "system"]
    text: str = Field(min_length=1, max_length=20000)
    event_type: str | None = Field(default=None, max_length=120)
    item_id: str | None = Field(default=None, max_length=120)
    response_id: str | None = Field(default=None, max_length=120)
    is_final: bool = True


class TranscriptRead(BaseModel):
    id: int
    role: str
    text: str
    event_type: str | None
    item_id: str | None
    response_id: str | None
    is_final: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class InterruptionCreate(BaseModel):
    reason: str = Field(default="manual", max_length=120)
    item_id: str | None = Field(default=None, max_length=120)
    response_id: str | None = Field(default=None, max_length=120)
    openai_event_id: str | None = Field(default=None, max_length=120)


class InterruptionRead(BaseModel):
    id: int
    reason: str
    item_id: str | None
    response_id: str | None
    openai_event_id: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class SessionEndResponse(BaseModel):
    session_id: str
    status: str
    ended_at: datetime


class HealthResponse(BaseModel):
    status: str
    app: str


class ErrorResponse(BaseModel):
    detail: str | dict[str, Any]
