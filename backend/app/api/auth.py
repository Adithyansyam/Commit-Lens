"""
Auth API — registration, login, logout, profile
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func, select
from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import timedelta
import firebase_admin
from firebase_admin import auth as firebase_auth
import httpx

from app.core.config import settings
from app.core.database import get_db
from app.core.security import (
    get_password_hash, verify_password,
    create_access_token, create_refresh_token, verify_token,
    encrypt_token,
)
from app.models.models import User

router = APIRouter()
security = HTTPBearer()


# ─── Schemas ──────────────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    name: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class FirebaseSessionRequest(BaseModel):
    id_token: str
    # GitHub OAuth access token forwarded from the popup sign-in. Only accepted
    # when the Firebase token really came from the GitHub provider, and stored
    # encrypted (never in Firestore, never returned to the client).
    github_access_token: Optional[str] = None


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: dict


class ProfileUpdate(BaseModel):
    name: Optional[str] = None
    avatar_url: Optional[str] = None


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str


# ─── Helpers ──────────────────────────────────────────────────────────────────

def user_to_dict(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "avatar_url": user.avatar_url,
        "github_login": user.github_login,
        "plan": user.plan,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


def get_firebase_admin_app():
    try:
        return firebase_admin.get_app("commit-lens")
    except ValueError:
        return firebase_admin.initialize_app(
            options={"projectId": settings.FIREBASE_PROJECT_ID},
            name="commit-lens",
        )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    token = credentials.credentials
    payload = verify_token(token, "access")
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    user_id = payload.get("sub")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")

    return user


# ─── Endpoints ────────────────────────────────────────────────────────────────

async def resolve_github_login(access_token: str) -> Optional[str]:
    """Resolve the GitHub account login for a valid OAuth access token."""
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(
                "https://api.github.com/user",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Accept": "application/vnd.github+json",
                    "User-Agent": "commitlens",
                },
            )
        if response.status_code == 200:
            login = response.json().get("login")
            if isinstance(login, str) and login.strip():
                return login.strip()[:255]
    except httpx.HTTPError:
        return None
    return None


@router.post("/firebase-session", response_model=TokenResponse)
async def create_firebase_session(
    req: FirebaseSessionRequest,
    db: AsyncSession = Depends(get_db),
):
    try:
        claims = firebase_auth.verify_id_token(
            req.id_token,
            app=get_firebase_admin_app(),
        )
    except firebase_auth.InvalidIdTokenError as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired Firebase ID token") from exc
    except firebase_auth.CertificateFetchError as exc:
        raise HTTPException(
            status_code=503,
            detail="Firebase token verification is temporarily unavailable",
        ) from exc

    email_claim = claims.get("email")
    if not isinstance(email_claim, str) or not email_claim.strip():
        raise HTTPException(status_code=401, detail="Firebase account must have an email address")

    email = email_claim.strip().casefold()

    sign_in_provider = claims.get("firebase", {}).get("sign_in_provider")
    github_access_token = None
    if req.github_access_token and sign_in_provider == "github.com":
        github_access_token = req.github_access_token.strip() or None

    github_login = await resolve_github_login(github_access_token) if github_access_token else None

    result = await db.execute(select(User).where(func.lower(User.email) == email))
    user = result.scalar_one_or_none()

    if not user:
        name_claim = claims.get("name")
        picture_claim = claims.get("picture")
        user = User(
            email=email,
            name=name_claim.strip()[:255] if isinstance(name_claim, str) and name_claim.strip() else email.split("@", 1)[0],
            avatar_url=picture_claim[:500] if isinstance(picture_claim, str) and picture_claim else None,
            github_login=github_login,
            github_token_encrypted=encrypt_token(github_access_token) if github_access_token else None,
            plan="free",
            is_active=True,
            is_verified=bool(claims.get("email_verified")),
        )
        db.add(user)
        await db.flush()
        await db.refresh(user)
    else:
        if not user.is_active:
            raise HTTPException(status_code=403, detail="Account is inactive")
        # Enrich an existing account when it signs in through GitHub.
        if github_login:
            user.github_login = github_login
        if github_access_token:
            user.github_token_encrypted = encrypt_token(github_access_token)
        if not user.avatar_url:
            picture_claim = claims.get("picture")
            if isinstance(picture_claim, str) and picture_claim:
                user.avatar_url = picture_claim[:500]
        await db.flush()

    access_token = create_access_token({"sub": user.id})
    refresh_token = create_refresh_token({"sub": user.id})
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user=user_to_dict(user),
    )


@router.post("/register", response_model=TokenResponse)
async def register(req: RegisterRequest, db: AsyncSession = Depends(get_db)):
    # Check if email already exists
    result = await db.execute(select(User).where(User.email == req.email))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    # Create user
    user = User(
        email=req.email,
        hashed_password=get_password_hash(req.password),
        name=req.name,
        plan="free",
        is_active=True,
        is_verified=False,
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)

    access_token = create_access_token({"sub": user.id})
    refresh_token = create_refresh_token({"sub": user.id})

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user=user_to_dict(user),
    )


@router.post("/login", response_model=TokenResponse)
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == req.email))
    user = result.scalar_one_or_none()

    if not user or not user.hashed_password or not verify_password(req.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is inactive")

    access_token = create_access_token({"sub": user.id})
    refresh_token = create_refresh_token({"sub": user.id})

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user=user_to_dict(user),
    )


@router.post("/refresh")
async def refresh_token(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
):
    payload = verify_token(credentials.credentials, "refresh")
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    user_id = payload.get("sub")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    access_token = create_access_token({"sub": user.id})
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/me")
async def get_me(current_user: User = Depends(get_current_user)):
    return user_to_dict(current_user)


@router.put("/profile")
async def update_profile(
    req: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if req.name:
        current_user.name = req.name
    if req.avatar_url:
        current_user.avatar_url = req.avatar_url
    await db.flush()
    return user_to_dict(current_user)


@router.post("/forgot-password")
async def forgot_password(req: PasswordResetRequest, db: AsyncSession = Depends(get_db)):
    # In production: send email with reset token
    # For now, just acknowledge (don't reveal if email exists)
    return {"message": "If this email is registered, a reset link has been sent."}


@router.post("/logout")
async def logout(current_user: User = Depends(get_current_user)):
    # In production: invalidate refresh token in DB/Redis
    return {"message": "Logged out successfully"}
