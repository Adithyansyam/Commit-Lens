"""
Commits API — individual commit details and risk
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.core.database import get_db
from app.models.models import Commit, CommitFile, Repository
from app.api.auth import get_current_user
from app.models.models import User

router = APIRouter()


@router.get("/{commit_id}")
async def get_commit(
    commit_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Commit).where(Commit.id == commit_id))
    commit = result.scalar_one_or_none()

    if not commit:
        # Try by SHA
        result = await db.execute(select(Commit).where(Commit.sha.startswith(commit_id)))
        commit = result.scalar_one_or_none()

    if not commit:
        raise HTTPException(status_code=404, detail="Commit not found")

    # Verify ownership
    repo_result = await db.execute(
        select(Repository).where(
            Repository.id == commit.repository_id,
            Repository.owner_id == current_user.id,
        )
    )
    if not repo_result.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Access denied")

    # Get files
    files_result = await db.execute(
        select(CommitFile).where(CommitFile.commit_id == commit.id)
    )
    files = files_result.scalars().all()

    return {
        "id": commit.id,
        "sha": commit.sha,
        "short_sha": commit.short_sha,
        "message": commit.message,
        "message_summary": commit.message_summary,
        "author": {
            "name": commit.author_name,
            "email": commit.author_email,
            "login": commit.author_login,
            "avatar_url": commit.author_avatar,
        },
        "committed_at": commit.committed_at.isoformat(),
        "branch": commit.branch,
        "files_changed": commit.files_changed,
        "lines_added": commit.lines_added,
        "lines_removed": commit.lines_removed,
        "risk": {
            "score": commit.risk_score,
            "level": commit.risk_level,
            "is_bug_inducing": commit.is_bug_inducing,
            "bug_confidence": commit.bug_confidence,
            "explanation": commit.ai_risk_explanation,
            "factors": commit.risk_factors or {},
            "potential_impact": commit.potential_impact,
        },
        "ai_summary": commit.ai_summary,
        "files": [
            {
                "filename": f.filename,
                "status": f.status,
                "additions": f.additions,
                "deletions": f.deletions,
                "changes": f.changes,
                "risk_score": f.risk_score,
                "is_critical": f.is_critical,
                "file_type": f.file_type,
            }
            for f in files
        ],
    }
