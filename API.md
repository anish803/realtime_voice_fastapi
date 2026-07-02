# API Documentation

Base URL for local development:

```text
http://127.0.0.1:8000
```

All protected Realtime endpoints require:

```http
Authorization: Bearer <jwt_access_token>
```

## Health

### `GET /api/health`

Returns service health.

Response:

```json
{
  "status": "ok",
  "app": "Realtime Voice FastAPI"
}
```

## Authentication

### `POST /api/auth/register`

Creates a user for local/demo use.

Request:

```json
{
  "username": "demo",
  "password": "demo-pass-123"
}
```

Response:

```json
{
  "id": 1,
  "username": "demo",
  "is_active": true
}
```

### `POST /api/auth/token`

OAuth2 password form endpoint. Send as `application/x-www-form-urlencoded`.

Request body:

```text
username=demo&password=demo-pass-123
```

Response:

```json
{
  "access_token": "jwt-token",
  "token_type": "bearer"
}
```

### `GET /api/auth/me`

Returns the authenticated user.

## Realtime sessions

### `POST /api/realtime/sessions`

Creates a backend session record and requests a short-lived OpenAI Realtime client secret.

Request:

```json
{
  "model": "gpt-realtime",
  "voice": "marin",
  "language": "en",
  "instructions": "You are a concise, helpful realtime voice assistant.",
  "connection_mode": "webrtc"
}
```

Response:

```json
{
  "session_id": "8b86967d-fd24-4b44-8daa-040f472f9958",
  "status": "active",
  "connection_mode": "webrtc",
  "model": "gpt-realtime",
  "voice": "marin",
  "language": "en",
  "openai_session_id": "sess_abc123",
  "client_secret": {
    "value": "ek_...short_lived_secret...",
    "expires_at": 1782840000
  },
  "expires_at": "2026-06-30T16:40:00Z",
  "created_at": "2026-06-30T15:40:00Z"
}
```

Security note: the backend never returns the permanent OpenAI API key. It returns only the short-lived OpenAI client secret.

### `GET /api/realtime/sessions`

Lists up to 50 sessions owned by the authenticated user.

### `GET /api/realtime/sessions/{session_id}`

Gets one session owned by the authenticated user.

### `POST /api/realtime/sessions/{session_id}/transcripts`

Stores a final transcript turn. Intended to be called by the demo page after final Realtime transcript events are received.

Request:

```json
{
  "role": "user",
  "text": "Explain zero trust security.",
  "event_type": "conversation.item.input_audio_transcription.completed",
  "item_id": "item_123",
  "response_id": null,
  "is_final": true
}
```

### `GET /api/realtime/sessions/{session_id}/transcripts`

Returns saved final transcript turns.

### `POST /api/realtime/sessions/{session_id}/interruptions`

Records an interruption event.

Request:

```json
{
  "reason": "manual_button",
  "item_id": null,
  "response_id": null,
  "openai_event_id": null
}
```

### `POST /api/realtime/sessions/{session_id}/end`

Marks a session as ended.

Response:

```json
{
  "session_id": "8b86967d-fd24-4b44-8daa-040f472f9958",
  "status": "ended",
  "ended_at": "2026-06-30T15:50:00Z"
}
```

## Error behavior

- `401` if the JWT is missing, invalid, or expired.
- `404` if the session is not found or does not belong to the user.
- `409` if writing to a non-active session.
- `429` if per-user rate limits are exceeded or if OpenAI account quota is insufficient.
- `500` if `OPENAI_API_KEY` is missing.
