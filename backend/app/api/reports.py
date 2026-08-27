"""Reports API"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from pydantic import BaseModel
from typing import Optional

from app.core.database import get_db
from app.models.models import Report, Repository, RepositoryMetrics
from app.api.auth import get_current_user
from app.models.models import User

router = APIRouter()


class GenerateReportRequest(BaseModel):
    repository_id: str
    report_type: str = "full"
    title: Optional[str] = None


@router.post("/generate")
async def generate_report(
    req: GenerateReportRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    repo_result = await db.execute(
        select(Repository).where(
            Repository.id == req.repository_id,
            Repository.owner_id == current_user.id,
        )
    )
    repo = repo_result.scalar_one_or_none()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")

    title = req.title or f"CodeSentinel Report — {repo.full_name}"
    report = Report(
        repository_id=repo.id,
        user_id=current_user.id,
        report_type=req.report_type,
        title=title,
        data={"repository": repo.full_name, "generated_at": "now"},
        status="completed",
    )
    db.add(report)
    await db.flush()
    await db.refresh(report)

    return {
        "id": report.id,
        "title": report.title,
        "status": report.status,
        "created_at": report.created_at.isoformat(),
    }


@router.get("/{report_id}")
async def get_report(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Report).where(
            Report.id == report_id,
            Report.user_id == current_user.id,
        )
    )
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    return {
        "id": report.id,
        "title": report.title,
        "report_type": report.report_type,
        "data": report.data,
        "status": report.status,
        "created_at": report.created_at.isoformat(),
    }
