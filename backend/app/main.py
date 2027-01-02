"""
CodeSentinel AI — FastAPI Application Entry Point
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.database import create_tables
from app.api import auth, repositories, commits, pull_requests, agent, analysis, reports, demo, github, code_analysis, workdone


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    # Create database tables on startup (in production, use Alembic migrations)
    await create_tables()
    print(f"✅ CodeSentinel AI started — AI Provider: {settings.ai_provider}")
    print(f"   Demo mode: {settings.DEMO_MODE}")
    yield
    print("CodeSentinel AI shutting down...")


app = FastAPI(
    title="CodeSentinel AI",
    description="AI-powered GitHub repository risk and code intelligence platform",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# ─── CORS ─────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.FRONTEND_URL,
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Routes ───────────────────────────────────────────────────────────────────
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(github.router, prefix="/api/github", tags=["GitHub OAuth"])
app.include_router(repositories.router, prefix="/api/repositories", tags=["Repositories"])
app.include_router(commits.router, prefix="/api/commits", tags=["Commits"])
app.include_router(pull_requests.router, prefix="/api/pull-requests", tags=["Pull Requests"])
app.include_router(agent.router, prefix="/api/agent", tags=["AI Agent"])
app.include_router(analysis.router, prefix="/api/analysis", tags=["Analysis"])
app.include_router(reports.router, prefix="/api/reports", tags=["Reports"])
app.include_router(demo.router, prefix="/api/demo", tags=["Demo"])
app.include_router(code_analysis.router, prefix="/api/code",      tags=["Code Analysis"])
app.include_router(workdone.router,      prefix="/api/workdone",  tags=["Work Done"])


@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "CodeSentinel AI",
        "version": "1.0.0",
        "ai_provider": settings.ai_provider,
        "demo_mode": settings.DEMO_MODE,
    }
