# Testing and Demo Instructions

## 1. Install dependencies

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 2. Configure environment

```powershell
copy .env.example .env
notepad .env
```

Required values:

```env
JWT_SECRET_KEY=paste-a-long-random-secret-here
OPENAI_API_KEY=sk-proj-your-real-openai-api-key
```

## 3. Create demo user

```powershell
python -m app.scripts.create_demo_user --username demo --password demo-pass-123
```

## 4. Run automated tests

```powershell
python -m pytest
```

The tests mock the OpenAI client-secret call and do not require API quota.

## 5. Start local server

```powershell
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Open:

```text
http://127.0.0.1:8000/demo
```

## 6. Browser demo

1. Enter username `demo`.
2. Enter password `demo-pass-123`.
3. Click **Get JWT token**.
4. Click **Start voice session**.
5. Allow microphone permission.
6. Speak naturally.
7. Listen for assistant audio.
8. Check transcript output.
9. Ask a long question and click **Interrupt assistant** while it speaks.
10. Click **End session**.

## 7. API docs

Open:

```text
http://127.0.0.1:8000/docs
```

## 8. Quota/billing note

If the event log shows:

```text
429 insufficient_quota
```

then the FastAPI backend is working, but the OpenAI API account has no available API quota/credits or has hit a spending limit. Add API credits or increase the project budget, then retry.

## 9. Manual API test

Get token:

```powershell
$body = "username=demo&password=demo-pass-123"
$response = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/auth/token -Body $body -ContentType "application/x-www-form-urlencoded"
$token = $response.access_token
```

Create session:

```powershell
Invoke-RestMethod -Method Post `
  -Uri http://127.0.0.1:8000/api/realtime/sessions `
  -Headers @{ Authorization = "Bearer $token" } `
  -ContentType "application/json" `
  -Body '{"language":"en","connection_mode":"webrtc"}'
```
