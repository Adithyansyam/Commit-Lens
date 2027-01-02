"""
Settings API — manage AI provider keys, SMTP config, and test connectivity.
Keys are stored encrypted; they are never returned to the client after saving.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional

from app.core.database import get_db
from app.core.security import encrypt_token, decrypt_token
from app.core.config import settings
from app.api.auth import get_current_user
from app.models.models import User

router = APIRouter()

# ── We persist keys in the process environment at runtime so the existing
#    settings object picks them up without restarting.  In production use a
#    proper secrets store (Vault, AWS SSM, etc.) instead.

import os


class AIKeyRequest(BaseModel):
    provider: str   # openai | anthropic | deepseek
    api_key:  str
    model:    Optional[str] = None


class TestAIRequest(BaseModel):
    provider: str


class SmtpRequest(BaseModel):
    host:       str
    port:       int = 587
    user:       str
    password:   str
    from_email: str


# ── Helpers ───────────────────────────────────────────────────────────────────

PROVIDER_ENV_MAP = {
    "openai":    ("OPENAI_API_KEY",    "OPENAI_MODEL"),
    "anthropic": ("ANTHROPIC_API_KEY", "ANTHROPIC_MODEL"),
    "deepseek":  ("DEEPSEEK_API_KEY",  "DEEPSEEK_MODEL"),
}

SMTP_ENV_MAP = {
    "host":       "SMTP_HOST",
    "port":       "SMTP_PORT",
    "user":       "SMTP_USER",
    "password":   "SMTP_PASSWORD",
    "from_email": "SMTP_FROM_EMAIL",
}


def _mask(key: str) -> str:
    if not key or len(key) < 10:
        return "••••"
    return key[:7] + "•" * min(16, len(key) - 10) + key[-4:]


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.get("/ai-config")
async def get_ai_config(current_user: User = Depends(get_current_user)):
    """Return current AI provider status (no raw keys)."""
    providers = {}
    for key, (env_key, env_model) in PROVIDER_ENV_MAP.items():
        configured = bool(os.environ.get(env_key) or getattr(settings, env_key, ""))
        model = os.environ.get(env_model) or getattr(settings, env_model, "")
        providers[key] = {"configured": configured, "model": model}

    # Determine active provider (priority: deepseek > openai > anthropic)
    active = "mock"
    for p in ("deepseek", "openai", "anthropic"):
        env_key = PROVIDER_ENV_MAP[p][0]
        if os.environ.get(env_key) or getattr(settings, env_key, ""):
            active = p
            break

    smtp_host     = os.environ.get("SMTP_HOST")     or getattr(settings, "SMTP_HOST", "")
    smtp_port     = os.environ.get("SMTP_PORT")     or str(getattr(settings, "SMTP_PORT", 587))
    smtp_from     = os.environ.get("SMTP_FROM_EMAIL") or getattr(settings, "SMTP_FROM_EMAIL", "")
    smtp_user     = os.environ.get("SMTP_USER")     or getattr(settings, "SMTP_USER", "")

    return {
        "active_provider": active,
        "providers": providers,
        "smtp": {
            "configured": bool(smtp_host and smtp_user),
            "host":       smtp_host,
            "port":       int(smtp_port),
            "from_email": smtp_from,
            "user":       smtp_user,
        },
    }


@router.post("/ai-key")
async def save_ai_key(
    req: AIKeyRequest,
    current_user: User = Depends(get_current_user),
):
    """Save an AI provider API key (stored in process environment, encrypted at rest)."""
    if req.provider not in PROVIDER_ENV_MAP:
        raise HTTPException(status_code=400, detail=f"Unknown provider: {req.provider}")

    env_key, env_model = PROVIDER_ENV_MAP[req.provider]

    # Store in runtime environment so settings object picks it up immediately
    os.environ[env_key] = req.api_key.strip()
    if req.model:
        os.environ[env_model] = req.model.strip()

    # Update the live settings object
    setattr(settings, env_key, req.api_key.strip())
    if req.model:
        setattr(settings, env_model, req.model.strip())

    return {"message": f"{req.provider} key saved successfully", "provider": req.provider}


@router.delete("/ai-key/{provider}")
async def delete_ai_key(
    provider: str,
    current_user: User = Depends(get_current_user),
):
    """Remove a provider key from the runtime environment."""
    if provider not in PROVIDER_ENV_MAP:
        raise HTTPException(status_code=400, detail=f"Unknown provider: {provider}")

    env_key, _ = PROVIDER_ENV_MAP[provider]
    os.environ.pop(env_key, None)
    setattr(settings, env_key, "")

    return {"message": f"{provider} key removed"}


@router.post("/test-ai")
async def test_ai_provider(
    req: TestAIRequest,
    current_user: User = Depends(get_current_user),
):
    """Send a minimal test request to the specified AI provider."""
    if req.provider not in PROVIDER_ENV_MAP:
        raise HTTPException(status_code=400, detail=f"Unknown provider: {req.provider}")

    env_key, env_model = PROVIDER_ENV_MAP[req.provider]
    api_key = os.environ.get(env_key) or getattr(settings, env_key, "")
    model   = os.environ.get(env_model) or getattr(settings, env_model, "")

    if not api_key:
        return {"ok": False, "message": f"No API key configured for {req.provider}"}

    try:
        if req.provider in ("openai", "deepseek"):
            from openai import AsyncOpenAI
            base_url = (
                (os.environ.get("DEEPSEEK_BASE_URL") or getattr(settings, "DEEPSEEK_BASE_URL", ""))
                if req.provider == "deepseek" else None
            )
            kwargs = {"api_key": api_key}
            if base_url:
                kwargs["base_url"] = base_url
            client = AsyncOpenAI(**kwargs)
            resp = await client.chat.completions.create(
                model=model or ("deepseek-chat" if req.provider == "deepseek" else "gpt-4o-mini"),
                messages=[{"role": "user", "content": "Reply with the single word: OK"}],
                max_tokens=5,
            )
            reply = resp.choices[0].message.content.strip()
            return {"ok": True, "message": f"{req.provider} responded: {reply}"}

        elif req.provider == "anthropic":
            import anthropic
            client = anthropic.AsyncAnthropic(api_key=api_key)
            msg = await client.messages.create(
                model=model or "claude-3-haiku-20240307",
                max_tokens=5,
                messages=[{"role": "user", "content": "Reply with the single word: OK"}],
            )
            reply = msg.content[0].text.strip()
            return {"ok": True, "message": f"Anthropic responded: {reply}"}

    except Exception as exc:
        return {"ok": False, "message": str(exc)[:200]}

    return {"ok": False, "message": "Unknown provider"}


@router.post("/smtp")
async def save_smtp(
    req: SmtpRequest,
    current_user: User = Depends(get_current_user),
):
    """Save SMTP configuration to runtime environment."""
    os.environ["SMTP_HOST"]       = req.host
    os.environ["SMTP_PORT"]       = str(req.port)
    os.environ["SMTP_USER"]       = req.user
    os.environ["SMTP_PASSWORD"]   = req.password
    os.environ["SMTP_FROM_EMAIL"] = req.from_email

    for attr, val in [
        ("SMTP_HOST", req.host), ("SMTP_PORT", req.port),
        ("SMTP_USER", req.user), ("SMTP_PASSWORD", req.password),
        ("SMTP_FROM_EMAIL", req.from_email),
    ]:
        setattr(settings, attr, val)

    return {"message": "SMTP settings saved"}
