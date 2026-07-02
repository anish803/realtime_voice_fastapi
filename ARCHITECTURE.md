# Architecture Notes

## Goal

Build a backend prototype that enables a ChatGPT Voice Mode-like browser experience using OpenAI's Realtime API.

## Components

```text
User browser
  - Demo UI
  - Microphone permission
  - WebRTC peer connection
  - OpenAI Realtime data channel
  - Transcript display
  - Interrupt button

FastAPI backend
  - JWT authentication
  - Realtime session creation
  - OpenAI client secret generation
  - User-owned session records
  - Transcript persistence
  - Interruption records
  - Rate limiting
  - Session expiry

OpenAI Realtime API
  - Speech-to-speech model
  - WebRTC call creation
  - Voice activity detection
  - Assistant audio stream
  - Transcript events
```

## Sequence

```text
1. User logs in on /demo.
2. FastAPI returns a JWT access token.
3. Browser calls POST /api/realtime/sessions with the JWT.
4. FastAPI checks authentication and rate limit.
5. FastAPI calls OpenAI /v1/realtime/client_secrets using the permanent server-side API key.
6. OpenAI returns a short-lived client secret.
7. FastAPI stores metadata in voice_sessions and returns only the short-lived client secret.
8. Browser creates a WebRTC peer connection and gets microphone audio.
9. Browser sends its SDP offer directly to OpenAI /v1/realtime/calls using the short-lived client secret.
10. OpenAI returns an SDP answer.
11. Browser streams microphone audio to OpenAI and plays assistant audio.
12. Browser receives Realtime data channel events.
13. Browser displays and saves final transcript turns through FastAPI.
14. User can click Interrupt assistant, which sends response.cancel and stores an interruption record.
15. User ends the session, and FastAPI marks it ended.
```

## Data flow

Audio is not stored by default.

```text
Microphone audio: Browser -> OpenAI Realtime API
Assistant audio: OpenAI Realtime API -> Browser
Final transcript text: Browser -> FastAPI -> Database
Session metadata: FastAPI -> Database
Interruption metadata: Browser -> FastAPI -> Database
```

## Database tables

### users

Stores demo/application users with hashed passwords.

### voice_sessions

Stores session metadata:

- User ID
- Public session UUID
- Status
- Connection mode
- Model
- Voice
- Language
- OpenAI session ID if returned
- Client secret expiry timestamp
- Session expiry timestamp
- Created and ended timestamps

The client secret value is not stored.

### transcript_turns

Stores final transcript turns:

- Role
- Text
- Event type
- Item ID
- Response ID
- Final flag
- Created timestamp

### interruptions

Stores interruption metadata:

- Reason
- Item ID
- Response ID
- OpenAI event ID
- Created timestamp

## Security controls

| Requirement | Implementation |
|---|---|
| Permanent OpenAI API key not exposed | Stored only in `.env`, used only by FastAPI |
| Short-lived credentials only | Browser receives OpenAI Realtime client secret only |
| Authenticated users validated | JWT authentication required for Realtime APIs |
| Per-user rate limiting | In-memory fixed-window limiter by user ID |
| Raw audio not stored | Browser streams audio directly to OpenAI using WebRTC |
| Secrets not logged | Logging filter redacts API keys, bearer tokens, and client secrets |
| Sensitive transcripts not logged | Request bodies and transcript text are not intentionally logged |
| Session ownership enforced | Users can only access their own sessions |
| End/expire safely | End endpoint and expiry script update status |

## Why FastAPI

FastAPI fits the assessment's alternative backend stack and gives:

- Clean REST API implementation
- OpenAPI docs at `/docs`
- Pydantic validation
- OAuth2/JWT integration
- Async HTTP calls to OpenAI
- Easy testing with TestClient

## Production recommendations

For production, replace the prototype pieces as follows:

- SQLite -> PostgreSQL
- In-memory rate limiter -> Redis
- Local `.env` -> cloud secret manager
- Local development server -> ASGI server behind HTTPS reverse proxy
- Basic scripts -> scheduled jobs
- Minimal logs -> structured audit logs with redaction
- Demo frontend -> separate frontend/mobile app
