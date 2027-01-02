"""GitHub OAuth API and GitHub data endpoints"""
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import httpx

from app.core.config import settings
from app.core.database import get_db
from app.core.security import create_access_token, create_refresh_token, encrypt_token, decrypt_token
from app.models.models import User
from app.api.auth import get_current_user

router = APIRouter()


# ─── GitHub OAuth ──────────────────────────────────────────────────────────────

@router.get("/authorize")
async def github_authorize():
    """Redirect user to GitHub OAuth authorization page."""
    if not settings.GITHUB_CLIENT_ID:
        raise HTTPException(status_code=400, detail="GitHub OAuth not configured")

    github_auth_url = (
        f"https://github.com/login/oauth/authorize"
        f"?client_id={settings.GITHUB_CLIENT_ID}"
        f"&redirect_uri={settings.GITHUB_REDIRECT_URI}"
        f"&scope=repo,read:user,user:email"
        f"&state=codesentinel"
    )
    return RedirectResponse(url=github_auth_url)


@router.get("/callback")
async def github_callback(code: str, state: str, db: AsyncSession = Depends(get_db)):
    """Handle GitHub OAuth callback."""
    if not settings.GITHUB_CLIENT_ID or not settings.GITHUB_CLIENT_SECRET:
        raise HTTPException(status_code=400, detail="GitHub OAuth not configured")

    async with httpx.AsyncClient() as client:
        token_response = await client.post(
            "https://github.com/login/oauth/access_token",
            data={
                "client_id": settings.GITHUB_CLIENT_ID,
                "client_secret": settings.GITHUB_CLIENT_SECRET,
                "code": code,
                "redirect_uri": settings.GITHUB_REDIRECT_URI,
            },
            headers={"Accept": "application/json"},
        )
        token_data = token_response.json()

    github_token = token_data.get("access_token")
    if not github_token:
        raise HTTPException(status_code=400, detail="Failed to obtain GitHub access token")

    async with httpx.AsyncClient() as client:
        user_response = await client.get(
            "https://api.github.com/user",
            headers={"Authorization": f"token {github_token}"},
        )
        github_user = user_response.json()

        email_response = await client.get(
            "https://api.github.com/user/emails",
            headers={"Authorization": f"token {github_token}"},
        )
        emails = email_response.json()

    primary_email = next(
        (e["email"] for e in emails if e.get("primary") and e.get("verified")),
        github_user.get("email") or f"{github_user['login']}@github.com",
    )

    result = await db.execute(select(User).where(User.email == primary_email))
    user = result.scalar_one_or_none()

    if not user:
        user = User(
            email=primary_email,
            name=github_user.get("name") or github_user["login"],
            avatar_url=github_user.get("avatar_url"),
            github_login=github_user["login"],
            github_token_encrypted=encrypt_token(github_token),
            plan="free",
            is_active=True,
            is_verified=True,
        )
        db.add(user)
    else:
        user.github_login = github_user["login"]
        user.github_token_encrypted = encrypt_token(github_token)
        user.avatar_url = github_user.get("avatar_url")

    await db.flush()

    access_token = create_access_token({"sub": user.id})
    refresh_token = create_refresh_token({"sub": user.id})

    redirect_url = (
        f"{settings.FRONTEND_URL}/auth/callback"
        f"?access_token={access_token}"
        f"&refresh_token={refresh_token}"
    )
    return RedirectResponse(url=redirect_url)


# ─── GitHub Repos for connected user ──────────────────────────────────────────

@router.get("/repos")
async def list_github_repos(
    current_user: User = Depends(get_current_user),
):
    """
    Return the GitHub repositories visible to the signed-in user.
    Uses the GitHub token stored from Firebase popup sign-in.
    Falls back to the public GitHub API (60 req/h) if no token is stored.
    """
    token = None
    if current_user.github_token_encrypted:
        try:
            token = decrypt_token(current_user.github_token_encrypted)
        except Exception:
            token = None

    if not token:
        raise HTTPException(
            status_code=400,
            detail=(
                "No GitHub token found. Please sign in with GitHub so CommitLens "
                "can access your repositories."
            ),
        )

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "commitlens",
    }

    repos: list[dict] = []
    page = 1
    async with httpx.AsyncClient(timeout=15) as client:
        while True:
            resp = await client.get(
                "https://api.github.com/user/repos",
                headers=headers,
                params={
                    "per_page": 100,
                    "page": page,
                    "sort": "updated",
                    "affiliation": "owner,collaborator,organization_member",
                },
            )
            if resp.status_code == 401:
                raise HTTPException(
                    status_code=401,
                    detail="GitHub token is invalid or expired. Please sign in with GitHub again.",
                )
            if resp.status_code != 200:
                raise HTTPException(
                    status_code=502,
                    detail=f"GitHub API returned {resp.status_code}.",
                )
            batch = resp.json()
            if not batch:
                break
            repos.extend(batch)
            # GitHub paginates at 100; stop if we got a partial page
            if len(batch) < 100:
                break
            page += 1

    return [
        {
            "id": r["id"],
            "name": r["name"],
            "full_name": r["full_name"],
            "owner": r["owner"]["login"],
            "description": r.get("description") or "",
            "language": r.get("language") or "Unknown",
            "stars": r.get("stargazers_count", 0),
            "forks": r.get("forks_count", 0),
            "is_private": r.get("private", False),
            "default_branch": r.get("default_branch", "main"),
            "updated_at": r.get("updated_at"),
            "open_issues": r.get("open_issues_count", 0),
            "html_url": r.get("html_url", ""),
        }
        for r in repos
    ]
