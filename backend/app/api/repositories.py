"""
Repositories API — connect, list, analyze, metrics, commits, PRs, hotspots
"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, timezone

from app.core.database import get_db
from app.models.models import (
    Repository, Commit, PullRequest, Developer, CodeSmell,
    MergeConflict, FileHistory, RepositoryMetrics, Recommendation,
    AIInsight, AnalysisJob
)
from app.api.auth import get_current_user
from app.models.models import User

router = APIRouter()


class ConnectRepoRequest(BaseModel):
    owner: str
    name: str
    branch: str = "main"
    github_token: Optional[str] = None
    language: Optional[str] = None      # primary language confirmed by the user


# ─── Seed demo repository ─────────────────────────────────────────────────────

async def seed_demo_repo(repo_id: str, user_id: str, db: AsyncSession):
    """Seed demo repository with fake data."""
    from app.workers.demo_data import (
        DEMO_DEVELOPERS, DEMO_PULL_REQUESTS, DEMO_CODE_SMELLS,
        DEMO_MERGE_CONFLICTS, DEMO_AI_INSIGHTS, DEMO_RECOMMENDATIONS,
        generate_demo_commits
    )
    from datetime import timedelta

    now = datetime.now(timezone.utc)

    # Developers
    dev_map = {}
    for dev_data in DEMO_DEVELOPERS:
        import random
        dev = Developer(
            repository_id=repo_id,
            login=dev_data["login"],
            name=dev_data["name"],
            email=dev_data["email"],
            avatar_url=dev_data["avatar_url"],
            commit_count=random.randint(8, 45),
            pr_count=random.randint(2, 15),
            risky_commit_count=random.randint(1, 8),
            avg_risk_score=random.uniform(35, 75),
            lines_added=random.randint(500, 5000),
            lines_removed=random.randint(200, 2000),
            review_count=random.randint(3, 25),
            merge_conflict_count=random.randint(0, 4),
            primary_modules=dev_data["primary_modules"],
        )
        db.add(dev)
        dev_map[dev_data["login"]] = dev

    await db.flush()

    # Commits
    commits_data = generate_demo_commits(now)
    commit_objects = []
    for c in commits_data:
        commit = Commit(
            repository_id=repo_id,
            sha=c["sha"],
            short_sha=c["short_sha"],
            message=c["message"],
            message_summary=c["message_summary"],
            author_name=c["author_name"],
            author_email=c["author_email"],
            author_login=c["author_login"],
            author_avatar=c["author_avatar"],
            committed_at=c["committed_at"],
            branch=c.get("branch", "main"),
            files_changed=c["files_changed"],
            lines_added=c["lines_added"],
            lines_removed=c["lines_removed"],
            risk_score=c["risk_score"],
            risk_level=c["risk_level"],
            is_bug_inducing=c["is_bug_inducing"],
            bug_confidence=c["bug_confidence"],
            ai_summary=c["ai_summary"],
            ai_risk_explanation=c["ai_risk_explanation"],
            potential_impact=c["potential_impact"],
            risk_factors=c["risk_factors"],
            is_analyzed=True,
        )
        db.add(commit)
        commit_objects.append(commit)

    await db.flush()

    # Pull Requests
    import random
    for pr_data in DEMO_PULL_REQUESTS:
        days_ago = random.randint(1, 60)
        pr = PullRequest(
            repository_id=repo_id,
            github_pr_number=pr_data["github_pr_number"],
            title=pr_data["title"],
            description=pr_data["description"],
            author_login=pr_data["author_login"],
            author_avatar=f"https://api.dicebear.com/7.x/avataaars/svg?seed={pr_data['author_login']}",
            state=pr_data["state"],
            is_merged=pr_data["is_merged"],
            source_branch=f"feature/{pr_data['title'][:20].replace(' ', '-').lower()}",
            target_branch="main",
            created_at_github=now - timedelta(days=days_ago),
            merged_at=now - timedelta(days=days_ago - 2) if pr_data["is_merged"] else None,
            files_changed=pr_data["files_changed"],
            lines_added=pr_data["lines_added"],
            lines_removed=pr_data["lines_removed"],
            review_count=pr_data["review_count"],
            risk_score=pr_data["risk_score"],
            risk_level=pr_data["risk_level"],
            ai_summary=pr_data["ai_summary"],
            ai_risk_analysis=pr_data["ai_risk_analysis"],
            potential_problems=pr_data["potential_problems"],
            is_analyzed=True,
        )
        db.add(pr)

    # Code Smells
    for smell_data in DEMO_CODE_SMELLS:
        smell = CodeSmell(
            repository_id=repo_id,
            file_path=smell_data["file_path"],
            smell_type=smell_data["smell_type"],
            severity=smell_data["severity"],
            line_number=smell_data["line_number"],
            description=smell_data["description"],
            suggestion=smell_data["suggestion"],
        )
        db.add(smell)

    # Merge Conflicts
    for conflict_data in DEMO_MERGE_CONFLICTS:
        conflict = MergeConflict(
            repository_id=repo_id,
            source_branch=conflict_data["source_branch"],
            target_branch=conflict_data["target_branch"],
            conflicted_files=conflict_data["conflicted_files"],
            developers_involved=conflict_data["developers_involved"],
            is_resolved=conflict_data["is_resolved"],
            detected_at=now - timedelta(days=random.randint(1, 30)),
            resolved_at=now - timedelta(days=random.randint(0, 5)) if conflict_data["is_resolved"] else None,
        )
        db.add(conflict)

    # File History (hotspots)
    hotspots = [
        {"file_path": "src/auth/session.ts", "commit_count": 23, "bug_fix_count": 8, "contributor_count": 5, "conflict_count": 12, "smell_count": 2, "risk_score": 88},
        {"file_path": "src/payment/service.ts", "commit_count": 31, "bug_fix_count": 7, "contributor_count": 5, "conflict_count": 8, "smell_count": 3, "risk_score": 92},
        {"file_path": "src/auth/middleware.ts", "commit_count": 18, "bug_fix_count": 5, "contributor_count": 4, "conflict_count": 6, "smell_count": 2, "risk_score": 84},
        {"file_path": "src/lending/risk.ts", "commit_count": 12, "bug_fix_count": 2, "contributor_count": 2, "conflict_count": 3, "smell_count": 2, "risk_score": 71},
        {"file_path": "src/payment/currency.ts", "commit_count": 9, "bug_fix_count": 3, "contributor_count": 2, "conflict_count": 2, "smell_count": 2, "risk_score": 68},
        {"file_path": "src/db/schema.ts", "commit_count": 14, "bug_fix_count": 2, "contributor_count": 3, "conflict_count": 4, "smell_count": 1, "risk_score": 62},
        {"file_path": "src/config/security.ts", "commit_count": 7, "bug_fix_count": 1, "contributor_count": 2, "conflict_count": 1, "smell_count": 1, "risk_score": 58},
        {"file_path": "src/user/auth.ts", "commit_count": 11, "bug_fix_count": 2, "contributor_count": 3, "conflict_count": 2, "smell_count": 1, "risk_score": 52},
        {"file_path": "src/api/payment.ts", "commit_count": 19, "bug_fix_count": 3, "contributor_count": 4, "conflict_count": 3, "smell_count": 2, "risk_score": 61},
        {"file_path": "src/notifications/email.ts", "commit_count": 6, "bug_fix_count": 1, "contributor_count": 2, "conflict_count": 0, "smell_count": 0, "risk_score": 22},
    ]
    for hs in hotspots:
        fh = FileHistory(
            repository_id=repo_id,
            file_path=hs["file_path"],
            commit_count=hs["commit_count"],
            bug_fix_count=hs["bug_fix_count"],
            contributor_count=hs["contributor_count"],
            conflict_count=hs["conflict_count"],
            smell_count=hs["smell_count"],
            risk_score=hs["risk_score"],
            last_modified=now - timedelta(days=random.randint(0, 10)),
        )
        db.add(fh)

    # AI Insights
    for insight_data in DEMO_AI_INSIGHTS:
        insight = AIInsight(
            repository_id=repo_id,
            insight_type=insight_data["insight_type"],
            title=insight_data["title"],
            content=insight_data["content"],
            priority=insight_data["priority"],
        )
        db.add(insight)

    # Recommendations
    for rec_data in DEMO_RECOMMENDATIONS:
        rec = Recommendation(
            repository_id=repo_id,
            priority=rec_data["priority"],
            title=rec_data["title"],
            description=rec_data["description"],
            reason=rec_data["reason"],
            category=rec_data["category"],
            related_files=rec_data["related_files"],
            suggested_action=rec_data["suggested_action"],
            status="open",
        )
        db.add(rec)

    # Repository Metrics
    metrics = RepositoryMetrics(
        repository_id=repo_id,
        health_score=67.0,
        risk_score=71.0,
        quality_score=58.0,
        merge_quality=72.0,
        activity_score=85.0,
        risky_commit_count=12,
        suspicious_pr_count=3,
        code_smell_count=10,
        merge_conflict_count=5,
        active_devs=8,
    )
    db.add(metrics)

    # Mark job done
    job = AnalysisJob(
        repository_id=repo_id,
        status="completed",
        stage="complete",
        progress=100,
        stages_completed=["collector", "commit_analysis", "pr_analysis", "static_analysis", "risk_detection", "recommendations"],
        started_at=now,
        completed_at=now,
    )
    db.add(job)

    await db.flush()


# ─── Endpoints ────────────────────────────────────────────────────────────────

@router.post("/connect")
async def connect_repository(
    req: ConnectRepoRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    full_name = f"{req.owner}/{req.name}"

    # Check for existing repo
    result = await db.execute(
        select(Repository).where(
            Repository.owner_id == current_user.id,
            Repository.full_name == full_name,
        )
    )
    existing = result.scalar_one_or_none()
    if existing:
        return {"repository": _repo_to_dict(existing), "message": "Repository already connected"}

    # Is this the demo repo?
    is_demo = (full_name == "acme-corp/fintech-platform")

    repo = Repository(
        owner_id=current_user.id,
        github_owner=req.owner,
        github_name=req.name,
        full_name=full_name,
        default_branch=req.branch,
        language=req.language,          # user-confirmed primary language
        is_demo=is_demo,
        is_connected=True,
        health_score=67.0 if is_demo else None,
        risk_score=71.0 if is_demo else None,
    )
    db.add(repo)
    await db.flush()
    await db.refresh(repo)

    if is_demo:
        await seed_demo_repo(repo.id, current_user.id, db)
        repo.commit_count = 120
        repo.pr_count = len(DEMO_PULL_REQUESTS_COUNT)
        repo.contributor_count = 8
        repo.last_analyzed_at = datetime.now(timezone.utc)
    else:
        # Schedule real analysis job
        from app.workers.analysis import start_analysis
        background_tasks.add_task(start_analysis, repo.id, req.github_token or "")

    return {
        "repository": _repo_to_dict(repo),
        "message": "Repository connected successfully. Analysis starting...",
    }


DEMO_PULL_REQUESTS_COUNT = range(8)  # placeholder for count


@router.get("")
async def list_repositories(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Repository)
        .where(Repository.owner_id == current_user.id)
        .order_by(desc(Repository.updated_at))
    )
    repos = result.scalars().all()
    return [_repo_to_dict(r) for r in repos]


@router.get("/{repo_id}")
async def get_repository(
    repo_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    repo = await _get_repo_or_404(repo_id, current_user.id, db)
    return _repo_to_dict(repo)


@router.post("/{repo_id}/analyze")
async def analyze_repository(
    repo_id: str,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    repo = await _get_repo_or_404(repo_id, current_user.id, db)

    if repo.is_demo:
        return {"message": "Demo repository is always analyzed", "job_id": None}

    # Create analysis job
    job = AnalysisJob(repository_id=repo_id, status="pending", stage="queued", progress=0)
    db.add(job)
    await db.flush()

    from app.workers.analysis import start_analysis
    background_tasks.add_task(start_analysis, repo_id, "")

    return {"message": "Analysis started", "job_id": job.id}


@router.get("/{repo_id}/metrics")
async def get_metrics(
    repo_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    repo = await _get_repo_or_404(repo_id, current_user.id, db)

    result = await db.execute(
        select(RepositoryMetrics)
        .where(RepositoryMetrics.repository_id == repo_id)
        .order_by(desc(RepositoryMetrics.recorded_at))
        .limit(1)
    )
    metrics = result.scalar_one_or_none()

    if not metrics:
        return _default_metrics()

    return {
        "health_score": metrics.health_score,
        "risk_score": metrics.risk_score,
        "quality_score": metrics.quality_score,
        "merge_quality": metrics.merge_quality,
        "activity_score": metrics.activity_score,
        "risky_commit_count": metrics.risky_commit_count,
        "suspicious_pr_count": metrics.suspicious_pr_count,
        "code_smell_count": metrics.code_smell_count,
        "merge_conflict_count": metrics.merge_conflict_count,
        "active_devs": metrics.active_devs,
        "recorded_at": metrics.recorded_at.isoformat(),
    }


@router.get("/{repo_id}/commits")
async def get_commits(
    repo_id: str,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    risk_level: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _get_repo_or_404(repo_id, current_user.id, db)

    query = select(Commit).where(Commit.repository_id == repo_id)
    if risk_level:
        query = query.where(Commit.risk_level == risk_level)
    query = query.order_by(desc(Commit.committed_at)).offset((page - 1) * limit).limit(limit)

    result = await db.execute(query)
    commits = result.scalars().all()

    count_result = await db.execute(
        select(func.count()).select_from(Commit).where(Commit.repository_id == repo_id)
    )
    total = count_result.scalar()

    return {
        "commits": [_commit_to_dict(c) for c in commits],
        "total": total,
        "page": page,
        "limit": limit,
        "pages": (total + limit - 1) // limit,
    }


@router.get("/{repo_id}/pull-requests")
async def get_pull_requests(
    repo_id: str,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    state: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _get_repo_or_404(repo_id, current_user.id, db)

    query = select(PullRequest).where(PullRequest.repository_id == repo_id)
    if state:
        query = query.where(PullRequest.state == state)
    query = query.order_by(desc(PullRequest.created_at)).offset((page - 1) * limit).limit(limit)

    result = await db.execute(query)
    prs = result.scalars().all()

    count_result = await db.execute(
        select(func.count()).select_from(PullRequest).where(PullRequest.repository_id == repo_id)
    )
    total = count_result.scalar()

    return {
        "pull_requests": [_pr_to_dict(p) for p in prs],
        "total": total,
        "page": page,
        "limit": limit,
    }


@router.get("/{repo_id}/hotspots")
async def get_hotspots(
    repo_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _get_repo_or_404(repo_id, current_user.id, db)

    result = await db.execute(
        select(FileHistory)
        .where(FileHistory.repository_id == repo_id)
        .order_by(desc(FileHistory.risk_score))
        .limit(20)
    )
    files = result.scalars().all()

    return [
        {
            "file_path": f.file_path,
            "filename": f.file_path.split("/")[-1],
            "module": "/".join(f.file_path.split("/")[:-1]),
            "risk_score": f.risk_score,
            "commit_count": f.commit_count,
            "bug_fix_count": f.bug_fix_count,
            "contributor_count": f.contributor_count,
            "conflict_count": f.conflict_count,
            "smell_count": f.smell_count,
            "last_modified": f.last_modified.isoformat() if f.last_modified else None,
        }
        for f in files
    ]


@router.get("/{repo_id}/recommendations")
async def get_recommendations(
    repo_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _get_repo_or_404(repo_id, current_user.id, db)

    result = await db.execute(
        select(Recommendation)
        .where(Recommendation.repository_id == repo_id)
        .order_by(Recommendation.priority.desc())
        .limit(50)
    )
    recs = result.scalars().all()
    return [_rec_to_dict(r) for r in recs]


@router.get("/{repo_id}/developers")
async def get_developers(
    repo_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _get_repo_or_404(repo_id, current_user.id, db)

    result = await db.execute(
        select(Developer)
        .where(Developer.repository_id == repo_id)
        .order_by(desc(Developer.commit_count))
    )
    devs = result.scalars().all()
    return [_dev_to_dict(d) for d in devs]


@router.get("/{repo_id}/merge-conflicts")
async def get_merge_conflicts(
    repo_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _get_repo_or_404(repo_id, current_user.id, db)

    result = await db.execute(
        select(MergeConflict)
        .where(MergeConflict.repository_id == repo_id)
        .order_by(desc(MergeConflict.detected_at))
    )
    conflicts = result.scalars().all()
    return [
        {
            "id": c.id,
            "source_branch": c.source_branch,
            "target_branch": c.target_branch,
            "conflicted_files": c.conflicted_files or [],
            "developers_involved": c.developers_involved or [],
            "is_resolved": c.is_resolved,
            "detected_at": c.detected_at.isoformat(),
            "resolved_at": c.resolved_at.isoformat() if c.resolved_at else None,
        }
        for c in conflicts
    ]


@router.get("/{repo_id}/code-smells")
async def get_code_smells(
    repo_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _get_repo_or_404(repo_id, current_user.id, db)

    result = await db.execute(
        select(CodeSmell)
        .where(CodeSmell.repository_id == repo_id)
        .order_by(CodeSmell.severity.desc())
    )
    smells = result.scalars().all()
    return [
        {
            "id": s.id,
            "file_path": s.file_path,
            "smell_type": s.smell_type,
            "severity": s.severity,
            "line_number": s.line_number,
            "description": s.description,
            "suggestion": s.suggestion,
            "detected_at": s.detected_at.isoformat(),
        }
        for s in smells
    ]


@router.get("/{repo_id}/insights")
async def get_ai_insights(
    repo_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _get_repo_or_404(repo_id, current_user.id, db)

    result = await db.execute(
        select(AIInsight)
        .where(AIInsight.repository_id == repo_id)
        .order_by(AIInsight.priority.desc())
    )
    insights = result.scalars().all()
    return [
        {
            "id": i.id,
            "insight_type": i.insight_type,
            "title": i.title,
            "content": i.content,
            "priority": i.priority,
            "created_at": i.created_at.isoformat(),
        }
        for i in insights
    ]


@router.get("/{repo_id}/risk-trend")
async def get_risk_trend(
    repo_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Return risk trend data for charts (last 30 days, weekly buckets)."""
    await _get_repo_or_404(repo_id, current_user.id, db)

    from datetime import timedelta
    import random

    # For demo: generate plausible trend data
    now = datetime.now(timezone.utc)
    trend = []
    base_risk = 45
    for i in range(12, -1, -1):
        week_date = now - timedelta(weeks=i)
        base_risk = min(95, max(20, base_risk + random.uniform(-5, 8)))
        trend.append({
            "date": week_date.strftime("%Y-%m-%d"),
            "risk_score": round(base_risk, 1),
            "commit_count": random.randint(5, 25),
            "risky_commits": random.randint(1, 8),
        })
    return trend


# ─── Helpers ──────────────────────────────────────────────────────────────────

async def _get_repo_or_404(repo_id: str, user_id: str, db: AsyncSession) -> Repository:
    result = await db.execute(
        select(Repository).where(
            Repository.id == repo_id,
            Repository.owner_id == user_id,
        )
    )
    repo = result.scalar_one_or_none()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")
    return repo


def _repo_to_dict(r: Repository) -> dict:
    return {
        "id": r.id,
        "github_owner": r.github_owner,
        "github_name": r.github_name,
        "full_name": r.full_name,
        "description": r.description,
        "language": r.language,
        "default_branch": r.default_branch,
        "stars": r.stars,
        "forks": r.forks,
        "is_private": r.is_private,
        "is_demo": r.is_demo,
        "is_connected": r.is_connected,
        "health_score": r.health_score,
        "risk_score": r.risk_score,
        "commit_count": r.commit_count,
        "pr_count": r.pr_count,
        "contributor_count": r.contributor_count,
        "last_analyzed_at": r.last_analyzed_at.isoformat() if r.last_analyzed_at else None,
        "created_at": r.created_at.isoformat(),
    }


def _commit_to_dict(c: Commit) -> dict:
    return {
        "id": c.id,
        "sha": c.sha,
        "short_sha": c.short_sha,
        "message": c.message,
        "message_summary": c.message_summary,
        "author_name": c.author_name,
        "author_login": c.author_login,
        "author_avatar": c.author_avatar,
        "committed_at": c.committed_at.isoformat(),
        "files_changed": c.files_changed,
        "lines_added": c.lines_added,
        "lines_removed": c.lines_removed,
        "risk_score": c.risk_score,
        "risk_level": c.risk_level,
        "is_bug_inducing": c.is_bug_inducing,
        "bug_confidence": c.bug_confidence,
        "ai_summary": c.ai_summary,
        "is_analyzed": c.is_analyzed,
    }


def _pr_to_dict(p: PullRequest) -> dict:
    return {
        "id": p.id,
        "github_pr_number": p.github_pr_number,
        "title": p.title,
        "author_login": p.author_login,
        "author_avatar": p.author_avatar,
        "state": p.state,
        "is_merged": p.is_merged,
        "source_branch": p.source_branch,
        "target_branch": p.target_branch,
        "files_changed": p.files_changed,
        "lines_added": p.lines_added,
        "lines_removed": p.lines_removed,
        "review_count": p.review_count,
        "risk_score": p.risk_score,
        "risk_level": p.risk_level,
        "ai_summary": p.ai_summary,
        "created_at": p.created_at.isoformat(),
        "merged_at": p.merged_at.isoformat() if p.merged_at else None,
    }


def _rec_to_dict(r: Recommendation) -> dict:
    return {
        "id": r.id,
        "priority": r.priority,
        "title": r.title,
        "description": r.description,
        "reason": r.reason,
        "category": r.category,
        "related_files": r.related_files or [],
        "related_commits": r.related_commits or [],
        "suggested_action": r.suggested_action,
        "status": r.status,
        "created_at": r.created_at.isoformat(),
    }


def _dev_to_dict(d: Developer) -> dict:
    return {
        "id": d.id,
        "login": d.login,
        "name": d.name,
        "email": d.email,
        "avatar_url": d.avatar_url,
        "commit_count": d.commit_count,
        "pr_count": d.pr_count,
        "risky_commit_count": d.risky_commit_count,
        "avg_risk_score": round(d.avg_risk_score, 1),
        "lines_added": d.lines_added,
        "lines_removed": d.lines_removed,
        "review_count": d.review_count,
        "merge_conflict_count": d.merge_conflict_count,
        "primary_modules": d.primary_modules or [],
    }


def _default_metrics() -> dict:
    return {
        "health_score": 0, "risk_score": 0, "quality_score": 0,
        "merge_quality": 0, "activity_score": 0,
        "risky_commit_count": 0, "suspicious_pr_count": 0,
        "code_smell_count": 0, "merge_conflict_count": 0, "active_devs": 0,
    }
