"""
AI Agent API — chat interface for repository intelligence
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timezone

from app.core.database import get_db
from app.models.models import AgentConversation, Repository, Commit, RepositoryMetrics
from app.api.auth import get_current_user
from app.models.models import User
from app.agents.ai_provider import generate_agent_response

router = APIRouter()


class ChatRequest(BaseModel):
    question: str
    repository_id: Optional[str] = None
    conversation_id: Optional[str] = None


@router.post("/chat")
async def chat(
    req: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not req.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    # Build repository context
    context = {"user": current_user.name}
    repo = None

    if req.repository_id:
        repo_result = await db.execute(
            select(Repository).where(
                Repository.id == req.repository_id,
                Repository.owner_id == current_user.id,
            )
        )
        repo = repo_result.scalar_one_or_none()
        if repo:
            context["repository_name"] = repo.full_name
            context["language"] = repo.language
            context["health_score"] = repo.health_score
            context["risk_score"] = repo.risk_score
            context["commit_count"] = repo.commit_count
            context["contributor_count"] = repo.contributor_count

            # Top risky commits
            commits_result = await db.execute(
                select(Commit)
                .where(Commit.repository_id == repo.id)
                .order_by(desc(Commit.risk_score))
                .limit(5)
            )
            top_commits = commits_result.scalars().all()
            context["top_risky_commits"] = [
                {
                    "sha": c.short_sha,
                    "message": c.message_summary,
                    "risk_score": c.risk_score,
                    "author": c.author_login,
                }
                for c in top_commits
            ]

            # Metrics
            metrics_result = await db.execute(
                select(RepositoryMetrics)
                .where(RepositoryMetrics.repository_id == repo.id)
                .order_by(desc(RepositoryMetrics.recorded_at))
                .limit(1)
            )
            metrics = metrics_result.scalar_one_or_none()
            if metrics:
                context["metrics"] = {
                    "risky_commits": metrics.risky_commit_count,
                    "code_smells": metrics.code_smell_count,
                    "merge_conflicts": metrics.merge_conflict_count,
                    "active_devs": metrics.active_devs,
                }

    # Get or create conversation
    conversation = None
    if req.conversation_id:
        conv_result = await db.execute(
            select(AgentConversation).where(
                AgentConversation.id == req.conversation_id,
                AgentConversation.user_id == current_user.id,
            )
        )
        conversation = conv_result.scalar_one_or_none()

    if not conversation:
        conversation = AgentConversation(
            user_id=current_user.id,
            repository_id=req.repository_id,
            title=req.question[:60],
            messages=[],
        )
        db.add(conversation)
        await db.flush()

    # Generate AI response
    ai_response = await generate_agent_response(req.question, context)

    # Save messages
    messages = list(conversation.messages or [])
    messages.append({
        "role": "user",
        "content": req.question,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })
    messages.append({
        "role": "assistant",
        "content": ai_response.get("answer", ""),
        "evidence": ai_response.get("evidence", []),
        "confidence": ai_response.get("confidence", "medium"),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })
    conversation.messages = messages
    conversation.updated_at = datetime.now(timezone.utc)
    await db.flush()

    return {
        "conversation_id": conversation.id,
        "question": req.question,
        "answer": ai_response.get("answer", ""),
        "evidence": ai_response.get("evidence", []),
        "confidence": ai_response.get("confidence", "medium"),
        "note": ai_response.get("note"),
        "repository": repo.full_name if repo else None,
    }


@router.get("/conversations")
async def list_conversations(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(AgentConversation)
        .where(AgentConversation.user_id == current_user.id)
        .order_by(desc(AgentConversation.updated_at))
        .limit(20)
    )
    conversations = result.scalars().all()
    return [
        {
            "id": c.id,
            "title": c.title,
            "repository_id": c.repository_id,
            "message_count": len(c.messages or []),
            "created_at": c.created_at.isoformat(),
            "updated_at": c.updated_at.isoformat(),
        }
        for c in conversations
    ]


@router.get("/conversations/{conversation_id}")
async def get_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(AgentConversation).where(
            AgentConversation.id == conversation_id,
            AgentConversation.user_id == current_user.id,
        )
    )
    conversation = result.scalar_one_or_none()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    return {
        "id": conversation.id,
        "title": conversation.title,
        "repository_id": conversation.repository_id,
        "messages": conversation.messages or [],
        "created_at": conversation.created_at.isoformat(),
    }
