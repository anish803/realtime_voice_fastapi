# Realtime Voice Interface using FastAPI and OpenAI Realtime API

This repository is a backend prototype for a ChatGPT Voice Mode-like experience using OpenAI's Realtime API.

The project uses FastAPI for authentication, secure Realtime session creation, short-lived client secret generation, metadata storage, transcript storage, interruption tracking, rate limiting, and session expiry.

## What it does

- Authenticates users with JWT access tokens.
- Creates secure OpenAI Realtime voice sessions from the backend.
- Keeps the permanent OpenAI API key only on the server.
- Returns only short-lived OpenAI Realtime client secrets to the browser.
- Uses WebRTC from the browser to OpenAI for low-latency microphone and assistant audio.
- Displays realtime transcript events on the demo page.
- Stores final user and assistant transcript turns in SQLite.
- Supports manual assistant interruption using `response.cancel`.
- Enables server-side VAD interruption in the Realtime session configuration.
- Stores basic voice session metadata.
- Safely ends or expires sessions.
- Avoids storing raw audio by default.
- Avoids logging secrets, raw audio, and transcript bodies.

## Architecture

```text
Browser demo
  -> FastAPI auth/session APIs
  -> OpenAI Realtime client secret API
  -> Browser WebRTC connection to OpenAI Realtime API
  -> Transcript/interruption/session metadata saved in FastAPI database
```

The audio path is direct from browser to OpenAI over WebRTC after the backend mints a short-lived client secret. FastAPI does not proxy or store microphone audio.

## Requirements

- Python 3.11+
- OpenAI API key with active API quota/credits
- Chrome or Edge for the WebRTC demo

ChatGPT Plus/Pro is separate from OpenAI API billing. A live demo requires API credits/quota.

## Setup on Windows PowerShell

```powershell
cd C:\Users\anish\OneDrive\Desktop\realtime_voice_fastapi
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
notepad .env
```

Update `.env` with your real values:

```env
JWT_SECRET_KEY=paste-a-long-random-secret-here
OPENAI_API_KEY=sk-proj-your-real-openai-api-key
```

Do not commit `.env` to GitHub.

## Create database and demo user

FastAPI creates tables automatically on startup. You can also create/update the demo user with:

```powershell
python -m app.scripts.create_demo_user --username demo --password demo-pass-123
```

## Run the server

```powershell
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Open:

```text
http://127.0.0.1:8000/demo
```

Demo login:

```text
Username: demo
Password: demo-pass-123
```

## Demo steps

1. Open `/demo` in the browser.
2. Enter demo username and password.
3. Click **Get JWT token**.
4. Click **Start voice session**.
5. Allow microphone access.
6. Speak naturally.
7. Listen to assistant audio.
8. Watch user and assistant transcripts appear.
9. Click **Interrupt assistant** while the assistant is speaking.
10. Click **End session**.

## Run tests

```powershell
python -m pytest
```

The tests mock the OpenAI client-secret response, so they do not spend API quota.

## Useful endpoints

- `GET /api/health`
- `POST /api/auth/register`
- `POST /api/auth/token`
- `GET /api/auth/me`
- `POST /api/realtime/sessions`
- `GET /api/realtime/sessions`
- `GET /api/realtime/sessions/{session_id}`
- `POST /api/realtime/sessions/{session_id}/transcripts`
- `GET /api/realtime/sessions/{session_id}/transcripts`
- `POST /api/realtime/sessions/{session_id}/interruptions`
- `POST /api/realtime/sessions/{session_id}/end`

Interactive API docs:

```text
http://127.0.0.1:8000/docs
```

## Expire sessions

```powershell
python -m app.scripts.expire_sessions
```

In production, run this using a scheduler such as cron, Celery beat, Kubernetes CronJob, or a managed task scheduler.

## Production improvements

- Replace SQLite with PostgreSQL.
- Replace in-memory rate limiting with Redis.
- Use HTTPS only.
- Restrict CORS to known frontend domains.
- Store JWT signing secrets in a secret manager.
- Add structured audit logging without transcript bodies.
- Add observability and alerting.
- Add CI/CD deployment checks.
- Consider a sideband server connection for guardrails, monitoring, and tool calls.
