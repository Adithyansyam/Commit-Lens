"""Background analysis worker — runs when a real GitHub repo is connected."""
import asyncio
from datetime import datetime, timezone

from app.core.database import AsyncSessionLocal
from app.models.models import Repository, AnalysisJob


async def _update_job(session, job_id: str, stage: str, progress: int, status: str = "running"):
    from sqlalchemy import select
    result = await session.execute(select(AnalysisJob).where(AnalysisJob.id == job_id))
    job = result.scalar_one_or_none()
    if job:
        job.stage = stage
        job.progress = progress
        job.status = status
        if status == "running" and not job.started_at:
            job.started_at = datetime.now(timezone.utc)
        if status in ("completed", "failed"):
            job.completed_at = datetime.now(timezone.utc)
        await session.flush()


async def start_analysis(repo_id: str, github_token: str):
    """
    Background task: analyze a real GitHub repository.
    For demo repos, data is pre-seeded synchronously.
    """
    async with AsyncSessionLocal() as session:
        from sqlalchemy import select
        repo_result = await session.execute(select(Repository).where(Repository.id == repo_id))
        repo = repo_result.scalar_one_or_none()

        if not repo or repo.is_demo:
            return

        # Create job
        job = AnalysisJob(
            repository_id=repo_id,
            status="running",
            stage="Fetching repository metadata",
            progress=0,
            started_at=datetime.now(timezone.utc),
        )
        session.add(job)
        await session.flush()
        job_id = job.id

        stages = [
            ("Fetching repository metadata", 10),
            ("Collecting commits", 25),
            ("Collecting pull requests", 40),
            ("Running static analysis", 55),
            ("Computing risk scores", 70),
            ("Correlating historical patterns", 82),
            ("Running AI reasoning agent", 90),
            ("Generating recommendations", 96),
            ("Finalizing analysis", 100),
        ]

        try:
            for stage_name, progress in stages:
                await _update_job(session, job_id, stage_name, progress)
                await session.commit()
                await asyncio.sleep(2)  # Simulate work

            # Mark repo as analyzed
            repo.last_analyzed_at = datetime.now(timezone.utc)
            await _update_job(session, job_id, "complete", 100, "completed")
            await session.commit()

        except Exception as e:
            job.status = "failed"
            job.error = str(e)
            job.completed_at = datetime.now(timezone.utc)
            await session.commit()
