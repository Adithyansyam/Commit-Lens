"""
CodeSentinel AI — SQLAlchemy Database Models
"""
import uuid
from datetime import datetime, timezone
from typing import Optional, List
from sqlalchemy import (
    String, Integer, Float, Boolean, DateTime, Text, JSON,
    ForeignKey, UniqueConstraint, Index, Enum as SAEnum
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
import enum

from app.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


def new_uuid():
    return str(uuid.uuid4())


# ─── Enums ────────────────────────────────────────────────────────────────────

class UserPlan(str, enum.Enum):
    free = "free"
    pro = "pro"
    team = "team"


class RiskLevel(str, enum.Enum):
    very_low = "very_low"
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class BugConfidence(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"


class SmellSeverity(str, enum.Enum):
    info = "info"
    minor = "minor"
    major = "major"
    critical = "critical"


class JobStatus(str, enum.Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"


class RecommendationPriority(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class RecommendationStatus(str, enum.Enum):
    open = "open"
    in_progress = "in_progress"
    resolved = "resolved"
    dismissed = "dismissed"


# ─── User & Auth ──────────────────────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    hashed_password: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    avatar_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    github_login: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    github_token_encrypted: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    plan: Mapped[str] = mapped_column(String(20), default="free", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    repositories: Mapped[List["Repository"]] = relationship(back_populates="owner")
    reports: Mapped[List["Report"]] = relationship(back_populates="user")
    conversations: Mapped[List["AgentConversation"]] = relationship(back_populates="user")


# ─── Repository ────────────────────────────────────────────────────────────────

class Repository(Base):
    __tablename__ = "repositories"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    owner_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    github_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    github_owner: Mapped[str] = mapped_column(String(255), nullable=False)
    github_name: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(511), nullable=False)
    default_branch: Mapped[str] = mapped_column(String(255), default="main")
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    language: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    stars: Mapped[int] = mapped_column(Integer, default=0)
    forks: Mapped[int] = mapped_column(Integer, default=0)
    is_private: Mapped[bool] = mapped_column(Boolean, default=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    is_connected: Mapped[bool] = mapped_column(Boolean, default=False)
    last_analyzed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    commit_count: Mapped[int] = mapped_column(Integer, default=0)
    pr_count: Mapped[int] = mapped_column(Integer, default=0)
    contributor_count: Mapped[int] = mapped_column(Integer, default=0)
    health_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    risk_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    owner: Mapped["User"] = relationship(back_populates="repositories")
    commits: Mapped[List["Commit"]] = relationship(back_populates="repository", cascade="all, delete-orphan")
    pull_requests: Mapped[List["PullRequest"]] = relationship(back_populates="repository", cascade="all, delete-orphan")
    developers: Mapped[List["Developer"]] = relationship(back_populates="repository", cascade="all, delete-orphan")
    code_smells: Mapped[List["CodeSmell"]] = relationship(back_populates="repository", cascade="all, delete-orphan")
    merge_conflicts: Mapped[List["MergeConflict"]] = relationship(back_populates="repository", cascade="all, delete-orphan")
    file_histories: Mapped[List["FileHistory"]] = relationship(back_populates="repository", cascade="all, delete-orphan")
    metrics: Mapped[List["RepositoryMetrics"]] = relationship(back_populates="repository", cascade="all, delete-orphan")
    recommendations: Mapped[List["Recommendation"]] = relationship(back_populates="repository", cascade="all, delete-orphan")
    ai_insights: Mapped[List["AIInsight"]] = relationship(back_populates="repository", cascade="all, delete-orphan")
    analysis_jobs: Mapped[List["AnalysisJob"]] = relationship(back_populates="repository", cascade="all, delete-orphan")
    reports: Mapped[List["Report"]] = relationship(back_populates="repository")

    __table_args__ = (
        UniqueConstraint("owner_id", "full_name", name="uq_user_repo"),
        Index("ix_repo_owner_id", "owner_id"),
    )


# ─── Commits ───────────────────────────────────────────────────────────────────

class Commit(Base):
    __tablename__ = "commits"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    repository_id: Mapped[str] = mapped_column(String(36), ForeignKey("repositories.id"), nullable=False)
    sha: Mapped[str] = mapped_column(String(40), nullable=False)
    short_sha: Mapped[str] = mapped_column(String(8), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    message_summary: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    author_name: Mapped[str] = mapped_column(String(255), nullable=False)
    author_email: Mapped[str] = mapped_column(String(255), nullable=False)
    author_login: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    author_avatar: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    committed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    branch: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    files_changed: Mapped[int] = mapped_column(Integer, default=0)
    lines_added: Mapped[int] = mapped_column(Integer, default=0)
    lines_removed: Mapped[int] = mapped_column(Integer, default=0)
    # Risk analysis
    risk_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    risk_level: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    is_bug_inducing: Mapped[bool] = mapped_column(Boolean, default=False)
    bug_confidence: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    # AI content
    ai_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ai_risk_explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    potential_impact: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    risk_factors: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    is_analyzed: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    repository: Mapped["Repository"] = relationship(back_populates="commits")
    files: Mapped[List["CommitFile"]] = relationship(back_populates="commit", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint("repository_id", "sha", name="uq_commit_sha"),
        Index("ix_commit_repo_id", "repository_id"),
        Index("ix_commit_committed_at", "committed_at"),
    )


class CommitFile(Base):
    __tablename__ = "commit_files"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    commit_id: Mapped[str] = mapped_column(String(36), ForeignKey("commits.id"), nullable=False)
    filename: Mapped[str] = mapped_column(String(1000), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="modified")
    additions: Mapped[int] = mapped_column(Integer, default=0)
    deletions: Mapped[int] = mapped_column(Integer, default=0)
    changes: Mapped[int] = mapped_column(Integer, default=0)
    risk_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    is_critical: Mapped[bool] = mapped_column(Boolean, default=False)
    file_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    commit: Mapped["Commit"] = relationship(back_populates="files")

    __table_args__ = (Index("ix_commit_file_commit_id", "commit_id"),)


# ─── Pull Requests ─────────────────────────────────────────────────────────────

class PullRequest(Base):
    __tablename__ = "pull_requests"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    repository_id: Mapped[str] = mapped_column(String(36), ForeignKey("repositories.id"), nullable=False)
    github_pr_number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(1000), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    author_login: Mapped[str] = mapped_column(String(255), nullable=False)
    author_avatar: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    state: Mapped[str] = mapped_column(String(20), default="open")
    is_merged: Mapped[bool] = mapped_column(Boolean, default=False)
    source_branch: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    target_branch: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at_github: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    merged_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    files_changed: Mapped[int] = mapped_column(Integer, default=0)
    lines_added: Mapped[int] = mapped_column(Integer, default=0)
    lines_removed: Mapped[int] = mapped_column(Integer, default=0)
    review_count: Mapped[int] = mapped_column(Integer, default=0)
    comment_count: Mapped[int] = mapped_column(Integer, default=0)
    # Risk
    risk_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    risk_level: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    risk_factors: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    # AI
    ai_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ai_risk_analysis: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    potential_problems: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    changed_files_list: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    is_analyzed: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    repository: Mapped["Repository"] = relationship(back_populates="pull_requests")
    reviews: Mapped[List["PRReview"]] = relationship(back_populates="pull_request", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint("repository_id", "github_pr_number", name="uq_pr_number"),
        Index("ix_pr_repo_id", "repository_id"),
    )


class PRReview(Base):
    __tablename__ = "pr_reviews"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    pull_request_id: Mapped[str] = mapped_column(String(36), ForeignKey("pull_requests.id"), nullable=False)
    reviewer_login: Mapped[str] = mapped_column(String(255), nullable=False)
    reviewer_avatar: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    state: Mapped[str] = mapped_column(String(50), default="PENDING")
    submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    pull_request: Mapped["PullRequest"] = relationship(back_populates="reviews")


# ─── Developer ─────────────────────────────────────────────────────────────────

class Developer(Base):
    __tablename__ = "developers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    repository_id: Mapped[str] = mapped_column(String(36), ForeignKey("repositories.id"), nullable=False)
    login: Mapped[str] = mapped_column(String(255), nullable=False)
    name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    avatar_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    commit_count: Mapped[int] = mapped_column(Integer, default=0)
    pr_count: Mapped[int] = mapped_column(Integer, default=0)
    risky_commit_count: Mapped[int] = mapped_column(Integer, default=0)
    avg_risk_score: Mapped[float] = mapped_column(Float, default=0.0)
    lines_added: Mapped[int] = mapped_column(Integer, default=0)
    lines_removed: Mapped[int] = mapped_column(Integer, default=0)
    review_count: Mapped[int] = mapped_column(Integer, default=0)
    merge_conflict_count: Mapped[int] = mapped_column(Integer, default=0)
    primary_modules: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    repository: Mapped["Repository"] = relationship(back_populates="developers")

    __table_args__ = (
        UniqueConstraint("repository_id", "login", name="uq_dev_repo_login"),
        Index("ix_dev_repo_id", "repository_id"),
    )


# ─── Code Smells ──────────────────────────────────────────────────────────────

class CodeSmell(Base):
    __tablename__ = "code_smells"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    repository_id: Mapped[str] = mapped_column(String(36), ForeignKey("repositories.id"), nullable=False)
    commit_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("commits.id"), nullable=True)
    file_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    smell_type: Mapped[str] = mapped_column(String(100), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), default="minor")
    line_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    suggestion: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    repository: Mapped["Repository"] = relationship(back_populates="code_smells")

    __table_args__ = (Index("ix_smell_repo_id", "repository_id"),)


# ─── Merge Conflicts ──────────────────────────────────────────────────────────

class MergeConflict(Base):
    __tablename__ = "merge_conflicts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    repository_id: Mapped[str] = mapped_column(String(36), ForeignKey("repositories.id"), nullable=False)
    source_branch: Mapped[str] = mapped_column(String(255), nullable=False)
    target_branch: Mapped[str] = mapped_column(String(255), nullable=False)
    conflicted_files: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    developers_involved: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    is_resolved: Mapped[bool] = mapped_column(Boolean, default=False)
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    repository: Mapped["Repository"] = relationship(back_populates="merge_conflicts")

    __table_args__ = (Index("ix_conflict_repo_id", "repository_id"),)


# ─── File History ──────────────────────────────────────────────────────────────

class FileHistory(Base):
    __tablename__ = "file_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    repository_id: Mapped[str] = mapped_column(String(36), ForeignKey("repositories.id"), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    commit_count: Mapped[int] = mapped_column(Integer, default=0)
    bug_fix_count: Mapped[int] = mapped_column(Integer, default=0)
    contributor_count: Mapped[int] = mapped_column(Integer, default=0)
    conflict_count: Mapped[int] = mapped_column(Integer, default=0)
    smell_count: Mapped[int] = mapped_column(Integer, default=0)
    risk_score: Mapped[float] = mapped_column(Float, default=0.0)
    last_modified: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    top_contributors: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    repository: Mapped["Repository"] = relationship(back_populates="file_histories")

    __table_args__ = (
        UniqueConstraint("repository_id", "file_path", name="uq_file_history"),
        Index("ix_file_history_repo_id", "repository_id"),
    )


# ─── Repository Metrics ───────────────────────────────────────────────────────

class RepositoryMetrics(Base):
    __tablename__ = "repository_metrics"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    repository_id: Mapped[str] = mapped_column(String(36), ForeignKey("repositories.id"), nullable=False)
    health_score: Mapped[float] = mapped_column(Float, default=0.0)
    risk_score: Mapped[float] = mapped_column(Float, default=0.0)
    quality_score: Mapped[float] = mapped_column(Float, default=0.0)
    merge_quality: Mapped[float] = mapped_column(Float, default=0.0)
    activity_score: Mapped[float] = mapped_column(Float, default=0.0)
    risky_commit_count: Mapped[int] = mapped_column(Integer, default=0)
    suspicious_pr_count: Mapped[int] = mapped_column(Integer, default=0)
    code_smell_count: Mapped[int] = mapped_column(Integer, default=0)
    merge_conflict_count: Mapped[int] = mapped_column(Integer, default=0)
    active_devs: Mapped[int] = mapped_column(Integer, default=0)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    repository: Mapped["Repository"] = relationship(back_populates="metrics")

    __table_args__ = (Index("ix_metrics_repo_id", "repository_id"),)


# ─── AI Insights ──────────────────────────────────────────────────────────────

class AIInsight(Base):
    __tablename__ = "ai_insights"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    repository_id: Mapped[str] = mapped_column(String(36), ForeignKey("repositories.id"), nullable=False)
    insight_type: Mapped[str] = mapped_column(String(100), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    related_commits: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    related_files: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    priority: Mapped[str] = mapped_column(String(20), default="medium")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    repository: Mapped["Repository"] = relationship(back_populates="ai_insights")

    __table_args__ = (Index("ix_insight_repo_id", "repository_id"),)


# ─── Recommendations ──────────────────────────────────────────────────────────

class Recommendation(Base):
    __tablename__ = "recommendations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    repository_id: Mapped[str] = mapped_column(String(36), ForeignKey("repositories.id"), nullable=False)
    priority: Mapped[str] = mapped_column(String(20), default="medium")
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(100), default="general")
    related_files: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    related_commits: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    suggested_action: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="open")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    repository: Mapped["Repository"] = relationship(back_populates="recommendations")

    __table_args__ = (Index("ix_reco_repo_id", "repository_id"),)


# ─── Analysis Jobs ────────────────────────────────────────────────────────────

class AnalysisJob(Base):
    __tablename__ = "analysis_jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    repository_id: Mapped[str] = mapped_column(String(36), ForeignKey("repositories.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    stage: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    progress: Mapped[int] = mapped_column(Integer, default=0)
    stages_completed: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    repository: Mapped["Repository"] = relationship(back_populates="analysis_jobs")

    __table_args__ = (Index("ix_job_repo_id", "repository_id"),)


# ─── Agent Conversations ──────────────────────────────────────────────────────

class AgentConversation(Base):
    __tablename__ = "agent_conversations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    repository_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("repositories.id"), nullable=True)
    title: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    messages: Mapped[Optional[list]] = mapped_column(JSON, nullable=True, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    user: Mapped["User"] = relationship(back_populates="conversations")

    __table_args__ = (Index("ix_conv_user_id", "user_id"),)


# ─── Reports ──────────────────────────────────────────────────────────────────

class Report(Base):
    __tablename__ = "reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    repository_id: Mapped[str] = mapped_column(String(36), ForeignKey("repositories.id"), nullable=False)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    report_type: Mapped[str] = mapped_column(String(50), default="full")
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    file_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    repository: Mapped["Repository"] = relationship(back_populates="reports")
    user: Mapped["User"] = relationship(back_populates="reports")
