import hashlib
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx
from fastapi import HTTPException, status

from app.config import Settings

OPENAI_CLIENT_SECRETS_URL = "https://api.openai.com/v1/realtime/client_secrets"

LANGUAGE_NAMES = {
    "en": "English",
    "en-us": "English",
    "en-gb": "English",
    "hi": "Hindi",
    "ta": "Tamil",
    "te": "Telugu",
    "kn": "Kannada",
    "ml": "Malayalam",
    "bn": "Bengali",
    "mr": "Marathi",
}


def hash_instructions(instructions: str | None) -> str | None:
    if not instructions:
        return None
    return hashlib.sha256(instructions.encode("utf-8")).hexdigest()


def instructions_with_language(instructions: str, language: str | None) -> str:
    if not language:
        return instructions

    language_name = LANGUAGE_NAMES.get(language.lower(), language)
    language_rule = (
        f"Use {language_name} for all spoken and written responses unless the user explicitly asks "
        "to switch languages."
    )
    return f"{instructions.strip()}\n\n{language_rule}"


def session_config(
    *,
    settings: Settings,
    model: str,
    voice: str,
    language: str | None,
    instructions: str,
) -> dict[str, Any]:
    return {
        "type": "realtime",
        "model": model,
        "instructions": instructions_with_language(instructions, language),
        "audio": {
            "input": {
                "transcription": {
                    "model": settings.openai_transcription_model,
                    **({"language": language} if language else {}),
                },
                "turn_detection": {
                    "type": "server_vad",
                    "interrupt_response": True,
                    "create_response": True,
                },
            },
            "output": {
                "voice": voice,
            },
        },
    }


async def create_client_secret(
    *,
    settings: Settings,
    model: str,
    voice: str,
    language: str | None,
    instructions: str,
) -> dict[str, Any]:
    if not settings.openai_api_key or settings.openai_api_key.startswith("sk-proj-your"):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="OPENAI_API_KEY is not configured with a real API key.",
        )

    payload = {
        "session": session_config(
            settings=settings,
            model=model,
            voice=voice,
            language=language,
            instructions=instructions,
        ),
        "expires_after": {
            "anchor": "created_at",
            "seconds": settings.openai_client_secret_ttl_seconds,
        },
    }

    headers = {
        "Authorization": f"Bearer {settings.openai_api_key}",
        "Content-Type": "application/json",
    }

    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.post(
            OPENAI_CLIENT_SECRETS_URL,
            headers=headers,
            json=payload,
        )

    if response.status_code >= 400:
        try:
            error_body = response.json()
        except ValueError:
            error_body = response.text

        raise HTTPException(
            status_code=response.status_code,
            detail={"openai_error": error_body},
        )

    data = response.json()

    # OpenAI's current client secret response commonly returns:
    # {
    #   "value": "ek_...",
    #   "expires_at": 1234567890,
    #   "session": {...}
    # }
    #
    # Some older/alternate shapes may return:
    # {
    #   "client_secret": {
    #       "value": "ek_...",
    #       "expires_at": 1234567890
    #   }
    # }
    nested_client_secret = data.get("client_secret") or {}

    secret_value = (
        data.get("value")
        or nested_client_secret.get("value")
    )

    expires_at_unix = (
        data.get("expires_at")
        or nested_client_secret.get("expires_at")
    )

    if not secret_value:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={
                "message": "OpenAI did not return a client secret in a recognized format.",
                "response_keys": list(data.keys()),
            },
        )

    if expires_at_unix:
        client_secret_expires_at = datetime.fromtimestamp(
            int(expires_at_unix),
            tz=timezone.utc,
        )
    else:
        client_secret_expires_at = datetime.now(timezone.utc) + timedelta(
            seconds=settings.openai_client_secret_ttl_seconds
        )

    openai_session_id = (
        data.get("session", {}).get("id")
        or data.get("id")
    )

    return {
        "raw": data,
        "client_secret": {
            "value": secret_value,
            "expires_at": int(client_secret_expires_at.timestamp()),
        },
        "client_secret_expires_at": client_secret_expires_at,
        "openai_session_id": openai_session_id,
    }
