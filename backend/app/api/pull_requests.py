"""
Pull Requests API
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.models.models import PullRequest, PRReview, Repository
from app.api.auth import get_current_user
from app.models.models import User

router = APIRouter()


@router.get("/{pr_id}")
async def get_pull_request(
    pr_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(PullRequest).where(PullRequest.id == pr_id))
    pr = result.scalar_one_or_none()
    if not pr:
        raise HTTPException(status_code=404, detail="Pull request not found")

    repo_result = await db.execute(
        select(Repository).where(
            Repository.id == pr.repository_id,
            Repository.owner_id == current_user.id,
        )
    )
    if not repo_result.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Access denied")

    reviews_result = await db.execute(
        select(PRReview).where(PRReview.pull_request_id == pr.id)
    )
    reviews = reviews_result.scalars().all()

    return {
        "id": pr.id,
        "github_pr_number": pr.github_pr_number,
        "title": pr.title,
        "description": pr.description,
        "author": {
            "login": pr.author_login,
            "avatar_url": pr.author_avatar,
        },
        "state": pr.state,
        "is_merged": pr.is_merged,
        "source_branch": pr.source_branch,
        "target_branch": pr.target_branch,
        "created_at": pr.created_at.isoformat(),
        "merged_at": pr.merged_at.isoformat() if pr.merged_at else None,
        "files_changed": pr.files_changed,
        "lines_added": pr.lines_added,
        "lines_removed": pr.lines_removed,
        "changed_files": pr.changed_files_list or [],
        "risk": {
            "score": pr.risk_score,
            "level": pr.risk_level,
            "factors": pr.risk_factors or {},
            "analysis": pr.ai_risk_analysis,
            "potential_problems": pr.potential_problems,
        },
        "ai_summary": pr.ai_summary,
        "reviews": [
            {
                "reviewer_login": r.reviewer_login,
                "reviewer_avatar": r.reviewer_avatar,
                "state": r.state,
                "submitted_at": r.submitted_at.isoformat() if r.submitted_at else None,
            }
            for r in reviews
        ],
    }
