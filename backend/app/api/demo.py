"""Demo API — connect demo repository without GitHub auth"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.models.models import Repository
from app.api.auth import get_current_user
from app.models.models import User

router = APIRouter()

DEMO_FULL_NAME = "acme-corp/fintech-platform"


@router.post("/connect")
async def connect_demo(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Connect the demo repository — no GitHub token required."""
    # Check if already connected
    result = await db.execute(
        select(Repository).where(
            Repository.owner_id == current_user.id,
            Repository.full_name == DEMO_FULL_NAME,
        )
    )
    existing = result.scalar_one_or_none()

    if existing:
        return {
            "repository_id": existing.id,
            "message": "Demo repository already connected",
            "already_exists": True,
        }

    from app.api.repositories import ConnectRepoRequest
    from app.api.repositories import connect_repository

    # Delegate to the main connect endpoint
    req = ConnectRepoRequest(owner="acme-corp", name="fintech-platform", branch="main")
    response = await connect_repository(req, background_tasks, current_user, db)

    return {
        "repository_id": response["repository"]["id"],
        "message": "Demo repository connected and seeded with realistic data",
        "already_exists": False,
    }


@router.get("/status")
async def demo_status(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Repository).where(
            Repository.owner_id == current_user.id,
            Repository.full_name == DEMO_FULL_NAME,
        )
    )
    repo = result.scalar_one_or_none()
    return {
        "demo_connected": repo is not None,
        "repository_id": repo.id if repo else None,
    }
