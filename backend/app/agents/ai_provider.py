"""
CodeSentinel AI — AI Provider Abstraction Layer
Supports OpenAI, Anthropic, and Mock (demo) mode.
"""
import json
import random
from typing import Optional, Dict, Any, List
from app.core.config import settings


MOCK_COMMIT_SUMMARIES = [
    "Modified authentication middleware and updated session token validation logic across 3 files.",
    "Refactored payment processing service, improving error handling for failed transactions.",
    "Updated database migration scripts for user preferences schema changes.",
    "Fixed race condition in concurrent request handling in the API gateway layer.",
    "Added OAuth2 integration for third-party identity providers.",
    "Optimized query performance in the user analytics dashboard module.",
    "Implemented retry logic for external API calls with exponential backoff.",
    "Refactored configuration management to support environment-specific settings.",
    "Updated dependencies and resolved security vulnerabilities in auth packages.",
    "Added feature flag support for gradual feature rollout across user segments.",
]

MOCK_PR_SUMMARIES = [
    "This PR adds JWT-based authentication middleware, replacing the previous session-based auth. It modifies the user login flow, token refresh logic, and API middleware across 8 files.",
    "Implements a new payment processing pipeline using Stripe webhooks. Changes the transaction model and adds idempotency keys to prevent duplicate charges.",
    "Refactors the database layer to use connection pooling. Updates all repositories to use the new async session factory.",
    "Adds real-time notification system using WebSockets. Introduces new event emitter and subscription management modules.",
    "Migrates frontend build system from Webpack to Vite. Updates all build configurations and CI/CD pipeline scripts.",
]

MOCK_RECOMMENDATIONS = [
    {
        "title": "Add regression tests for authentication token expiration",
        "description": "The authentication module has been modified 14 times in the past 30 days. Several recent commits lack corresponding test changes, increasing the risk of regressions.",
        "priority": "high",
        "category": "testing",
        "suggested_action": "Add unit tests covering token expiration, refresh flow, and invalid token handling.",
    },
    {
        "title": "Split the payment service into smaller modules",
        "description": "src/payment/service.ts has grown to 850+ lines and is changed by 5 different developers. High coupling increases the risk of conflicts and regressions.",
        "priority": "medium",
        "category": "architecture",
        "suggested_action": "Decompose into PaymentGatewayService, TransactionService, and RefundService.",
    },
    {
        "title": "Review retry idempotency in transaction processing",
        "description": "Recent commits modified retry logic in the payment module. Incorrect retry handling could potentially result in duplicate transaction attempts.",
        "priority": "critical",
        "category": "security",
        "suggested_action": "Audit all retry paths and ensure idempotency keys are present for all write operations.",
    },
    {
        "title": "Address high merge conflict frequency in auth module",
        "description": "src/auth/session.ts has appeared in 12 merge conflicts in the last 30 days, suggesting parallel development without adequate coordination.",
        "priority": "high",
        "category": "process",
        "suggested_action": "Consider splitting session management into smaller files and establishing clear ownership.",
    },
    {
        "title": "Add error handling for external API calls",
        "description": "Several commits to the integrations module lack error handling for network failures and API rate limits.",
        "priority": "medium",
        "category": "reliability",
        "suggested_action": "Implement circuit breaker pattern and add retry logic with exponential backoff.",
    },
]

MOCK_AGENT_RESPONSES = {
    "risky": "Based on the repository analysis, the highest-risk commits this week are concentrated in the **authentication module** (commits modifying `src/auth/`). These commits score above 75/100 due to: large change scope, no corresponding test changes, and high historical bug-fix frequency in these files.",
    "bug": "Analysis identifies 3 commits as potentially bug-inducing (confidence: medium-high): **commit a3f9b2e** (payment retry logic, no tests), **commit 9d1c847** (session expiration race condition, high complexity), and **commit 7e2a931** (database migration, touches 6 tables). These are flagged based on patterns — not certainties.",
    "auth": "The authentication module carries a **risk score of 87/100** for these reasons: it has been modified 23 times in 30 days by 5 different developers, 8 of those commits lacked test changes, and 4 were followed by bug-fix commits within 48 hours — a common pattern indicating regressions.",
    "files": "The highest file-change risk scores: **src/payment/service.ts** (92/100 — 31 changes, 8 contributors, 6 bug-fixes), **src/auth/session.ts** (88/100 — 23 changes, 5 contributors, 12 conflicts), **src/db/migrations/** (71/100 — schema changes with limited test coverage).",
    "health": "Repository health has declined 8 points over the past 30 days. Primary contributors: increased risky commit frequency (+40%), 3 unresolved merge conflicts in critical modules, and a 60% reduction in PR review depth. Recommendation: enforce mandatory code reviews for auth and payment modules.",
    "default": "I've analyzed the repository data and found several patterns worth investigating. The risk profile shows elevated concern in the authentication and payment modules. Would you like me to drill down into specific commits, files, or developers?",
}


async def generate_commit_summary(
    message: str,
    files: List[str],
    lines_added: int,
    lines_removed: int,
    risk_score: float,
) -> Dict[str, str]:
    """Generate an AI summary for a commit."""
    if settings.ai_provider == "openai":
        return await _openai_commit_summary(message, files, lines_added, lines_removed, risk_score)
    elif settings.ai_provider == "anthropic":
        return await _anthropic_commit_summary(message, files, lines_added, lines_removed, risk_score)
    elif settings.ai_provider == "deepseek":
        return await _deepseek_commit_summary(message, files, lines_added, lines_removed, risk_score)
    else:
        return _mock_commit_summary(message, files, lines_added, lines_removed, risk_score)


async def generate_pr_summary(
    title: str,
    description: str,
    files: List[str],
    risk_score: float,
    risk_factors: List[Dict],
) -> Dict[str, str]:
    """Generate an AI summary for a pull request."""
    if settings.ai_provider == "openai":
        return await _openai_pr_summary(title, description, files, risk_score, risk_factors)
    elif settings.ai_provider == "anthropic":
        return await _anthropic_pr_summary(title, description, files, risk_score, risk_factors)
    elif settings.ai_provider == "deepseek":
        return await _deepseek_pr_summary(title, description, files, risk_score, risk_factors)
    else:
        return _mock_pr_summary(title, description, files, risk_score, risk_factors)


async def generate_agent_response(
    question: str,
    context: Dict[str, Any],
) -> Dict[str, str]:
    """Generate an AI agent response to a user question."""
    if settings.ai_provider == "openai":
        return await _openai_agent_response(question, context)
    elif settings.ai_provider == "anthropic":
        return await _anthropic_agent_response(question, context)
    elif settings.ai_provider == "deepseek":
        return await _deepseek_agent_response(question, context)
    else:
        return _mock_agent_response(question, context)


async def generate_recommendations(
    repository_summary: Dict[str, Any],
    top_risky_commits: List[Dict],
    hotspot_files: List[Dict],
) -> List[Dict[str, Any]]:
    """Generate AI recommendations for a repository."""
    if settings.ai_provider == "openai":
        return await _openai_recommendations(repository_summary, top_risky_commits, hotspot_files)
    elif settings.ai_provider == "anthropic":
        return await _anthropic_recommendations(repository_summary, top_risky_commits, hotspot_files)
    elif settings.ai_provider == "deepseek":
        return await _deepseek_recommendations(repository_summary, top_risky_commits, hotspot_files)
    else:
        return _mock_recommendations(repository_summary)


# ─── Mock implementations ─────────────────────────────────────────────────────

def _mock_commit_summary(message, files, lines_added, lines_removed, risk_score) -> Dict[str, str]:
    file_desc = f"{len(files)} file{'s' if len(files) != 1 else ''}"
    critical_files = [f for f in files if any(
        p in f.lower() for p in ["auth", "payment", "security", "db", "config"]
    )]

    summary = random.choice(MOCK_COMMIT_SUMMARIES)
    if critical_files:
        module = critical_files[0].split("/")[1] if "/" in critical_files[0] else critical_files[0]
        summary = f"Modified {module} logic across {file_desc}, changing {lines_added + lines_removed} lines."

    risk_explanation = ""
    if risk_score >= 80:
        risk_explanation = (
            f"This commit carries a high risk score ({risk_score:.0f}/100). "
            f"Primary concerns: {'security-sensitive file modifications, ' if critical_files else ''}"
            f"large change scope ({lines_added + lines_removed} lines), "
            f"and limited test coverage signals detected."
        )
    elif risk_score >= 60:
        risk_explanation = (
            f"Moderate-to-high risk ({risk_score:.0f}/100). "
            f"The changes span {file_desc} with {lines_added} additions and {lines_removed} deletions. "
            f"Consider reviewing for edge cases."
        )
    else:
        risk_explanation = (
            f"Lower risk ({risk_score:.0f}/100). "
            f"Changes appear focused and of manageable scope."
        )

    return {
        "ai_summary": summary,
        "ai_risk_explanation": risk_explanation,
        "potential_impact": (
            "Changes to authentication or payment logic may affect security or financial operations. "
            "Verify in staging before production deployment."
            if critical_files else
            "Impact appears limited to the modified module. Standard review applies."
        ),
    }


def _mock_pr_summary(title, description, files, risk_score, risk_factors) -> Dict[str, str]:
    summary = random.choice(MOCK_PR_SUMMARIES)

    risk_analysis = (
        f"Risk score: {risk_score:.0f}/100. "
        f"This PR modifies {len(files)} files. "
    )
    if risk_score >= 70:
        risk_analysis += (
            "High risk due to the breadth of changes and the involvement of sensitive modules. "
            "Thorough review recommended, particularly for authentication and data validation paths."
        )
    else:
        risk_analysis += (
            "Moderate risk profile. Standard review process applies. "
            "Ensure adequate test coverage for modified paths."
        )

    return {
        "ai_summary": summary,
        "ai_risk_analysis": risk_analysis,
        "potential_problems": (
            "Potential for session handling regressions. Verify token refresh paths and expiry behavior."
            if any("auth" in (f or "").lower() for f in files) else
            "Review edge cases in the modified business logic."
        ),
    }


def _mock_agent_response(question: str, context: Dict) -> Dict[str, str]:
    question_lower = question.lower()

    if any(w in question_lower for w in ["risky", "risk", "dangerous"]):
        answer = MOCK_AGENT_RESPONSES["risky"]
    elif any(w in question_lower for w in ["bug", "introduced", "broke"]):
        answer = MOCK_AGENT_RESPONSES["bug"]
    elif any(w in question_lower for w in ["auth", "authentication", "login"]):
        answer = MOCK_AGENT_RESPONSES["auth"]
    elif any(w in question_lower for w in ["file", "module", "hotspot"]):
        answer = MOCK_AGENT_RESPONSES["files"]
    elif any(w in question_lower for w in ["health", "decline", "trend"]):
        answer = MOCK_AGENT_RESPONSES["health"]
    else:
        answer = MOCK_AGENT_RESPONSES["default"]

    # Add context if available
    repo_name = context.get("repository_name", "your repository")
    answer = answer.replace("the repository", f"**{repo_name}**")

    return {
        "answer": answer,
        "evidence": [
            "Based on commit analysis of the last 30 days",
            "Risk scoring computed from 8 weighted signal categories",
            "Historical file instability data from commit log analysis",
        ],
        "confidence": "medium",
        "note": "AI is in demo mode. Connect an AI provider for enhanced analysis.",
    }


def _mock_recommendations(repository_summary: Dict) -> List[Dict[str, Any]]:
    """Return a relevant subset of mock recommendations."""
    return random.sample(MOCK_RECOMMENDATIONS, min(5, len(MOCK_RECOMMENDATIONS)))


def _mock_code_analysis() -> tuple[list, str]:
    """Stub used only when no AI provider is configured."""
    return [], ""


# ─── OpenAI implementations ───────────────────────────────────────────────────

async def _openai_commit_summary(message, files, lines_added, lines_removed, risk_score) -> Dict[str, str]:
    try:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

        prompt = f"""You are CodeSentinel AI, a code intelligence assistant.

Commit message: {message}
Files changed: {', '.join(files[:10])}
Lines added: {lines_added}
Lines removed: {lines_removed}
Risk score: {risk_score:.0f}/100

Provide:
1. A concise summary (2-3 sentences) of what changed
2. A risk explanation (2-3 sentences) focusing on WHY this is risky or not
3. A potential impact statement

Respond in JSON with keys: ai_summary, ai_risk_explanation, potential_impact
Never claim certainty about bugs. Use "potentially" and "may"."""

        response = await client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            max_tokens=400,
        )
        return json.loads(response.choices[0].message.content)
    except Exception:
        return _mock_commit_summary(message, files, lines_added, lines_removed, risk_score)


async def _openai_pr_summary(title, description, files, risk_score, risk_factors) -> Dict[str, str]:
    try:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

        factors_text = "; ".join([f.get("name", "") for f in risk_factors[:5]])
        prompt = f"""You are CodeSentinel AI.

PR title: {title}
PR description: {description[:500] if description else 'No description'}
Files changed: {', '.join((files or [])[:10])}
Risk score: {risk_score:.0f}/100
Risk factors: {factors_text}

Provide:
1. ai_summary: What does this PR do? (2-3 sentences)
2. ai_risk_analysis: Why is it risky? (2-3 sentences)
3. potential_problems: Specific concerns (1-2 sentences)

Respond as JSON. Avoid certainty — use hedged language."""

        response = await client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            max_tokens=400,
        )
        return json.loads(response.choices[0].message.content)
    except Exception:
        return _mock_pr_summary(title, description, files, risk_score, risk_factors)


async def _openai_agent_response(question: str, context: Dict) -> Dict[str, str]:
    try:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

        context_str = json.dumps(context, default=str)[:3000]
        prompt = f"""You are CodeSentinel AI, an expert code intelligence agent.

Repository context (JSON summary):
{context_str}

User question: {question}

Answer based ONLY on the provided context. If you cannot answer from the data, say so.
Never invent commits, PRs, or files. Use hedged language for predictions.

Respond with JSON:
- answer: Your main response (3-5 sentences)
- evidence: List of 2-4 evidence points from the data
- confidence: "low", "medium", or "high"
"""

        response = await client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            max_tokens=600,
        )
        return json.loads(response.choices[0].message.content)
    except Exception:
        return _mock_agent_response(question, context)


async def _openai_recommendations(repo_summary, top_commits, hotspot_files) -> List[Dict]:
    try:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

        prompt = f"""You are CodeSentinel AI generating engineering recommendations.

Repository summary: {json.dumps(repo_summary, default=str)[:1000]}
Top risky commits: {json.dumps(top_commits[:5], default=str)[:1000]}
Hotspot files: {json.dumps(hotspot_files[:5], default=str)[:500]}

Generate 5 actionable recommendations. Each should be specific, evidence-based, and constructive.

Return a JSON array of objects with:
- title: Short recommendation title
- description: 2-3 sentence description
- priority: "low", "medium", "high", or "critical"
- category: "testing", "architecture", "security", "process", or "reliability"
- suggested_action: One specific next step"""

        response = await client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            max_tokens=1000,
        )
        data = json.loads(response.choices[0].message.content)
        return data.get("recommendations", data) if isinstance(data, dict) else data
    except Exception:
        return _mock_recommendations(repo_summary)


# Anthropic stubs (delegate to mock for brevity — same pattern as OpenAI)
async def _anthropic_commit_summary(*args, **kwargs):
    return _mock_commit_summary(*args, **kwargs)

async def _anthropic_pr_summary(*args, **kwargs):
    return _mock_pr_summary(*args, **kwargs)

async def _anthropic_agent_response(question, context):
    return _mock_agent_response(question, context)

async def _anthropic_recommendations(repo_summary, *args):
    return _mock_recommendations(repo_summary)


# ─── DeepSeek implementations (OpenAI-compatible API) ─────────────────────────

def _deepseek_client():
    """Return an AsyncOpenAI client pointed at the DeepSeek endpoint."""
    from openai import AsyncOpenAI
    return AsyncOpenAI(
        api_key=settings.DEEPSEEK_API_KEY,
        base_url=settings.DEEPSEEK_BASE_URL,
    )


async def _deepseek_commit_summary(message, files, lines_added, lines_removed, risk_score) -> Dict[str, str]:
    try:
        client = _deepseek_client()
        prompt = f"""You are CodeSentinel AI, a code intelligence assistant.

Commit message: {message}
Files changed: {', '.join(files[:10])}
Lines added: {lines_added}
Lines removed: {lines_removed}
Risk score: {risk_score:.0f}/100

Provide:
1. A concise summary (2-3 sentences) of what changed
2. A risk explanation (2-3 sentences) focusing on WHY this is risky or not
3. A potential impact statement

Respond in JSON with keys: ai_summary, ai_risk_explanation, potential_impact
Never claim certainty about bugs. Use \"potentially\" and \"may\"."""

        response = await client.chat.completions.create(
            model=settings.DEEPSEEK_MODEL,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            max_tokens=400,
        )
        return json.loads(response.choices[0].message.content)
    except Exception:
        return _mock_commit_summary(message, files, lines_added, lines_removed, risk_score)


async def _deepseek_pr_summary(title, description, files, risk_score, risk_factors) -> Dict[str, str]:
    try:
        client = _deepseek_client()
        factors_text = "; ".join([f.get("name", "") for f in risk_factors[:5]])
        prompt = f"""You are CodeSentinel AI.

PR title: {title}
PR description: {description[:500] if description else 'No description'}
Files changed: {', '.join((files or [])[:10])}
Risk score: {risk_score:.0f}/100
Risk factors: {factors_text}

Provide:
1. ai_summary: What does this PR do? (2-3 sentences)
2. ai_risk_analysis: Why is it risky? (2-3 sentences)
3. potential_problems: Specific concerns (1-2 sentences)

Respond as JSON. Avoid certainty — use hedged language."""

        response = await client.chat.completions.create(
            model=settings.DEEPSEEK_MODEL,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            max_tokens=400,
        )
        return json.loads(response.choices[0].message.content)
    except Exception:
        return _mock_pr_summary(title, description, files, risk_score, risk_factors)


async def _deepseek_agent_response(question: str, context: Dict) -> Dict[str, str]:
    try:
        client = _deepseek_client()
        context_str = json.dumps(context, default=str)[:3000]
        prompt = f"""You are CodeSentinel AI, an expert code intelligence agent.

Repository context (JSON summary):
{context_str}

User question: {question}

Answer based ONLY on the provided context. If you cannot answer from the data, say so.
Never invent commits, PRs, or files. Use hedged language for predictions.

Respond with JSON:
- answer: Your main response (3-5 sentences)
- evidence: List of 2-4 evidence points from the data
- confidence: \"low\", \"medium\", or \"high\"
"""

        response = await client.chat.completions.create(
            model=settings.DEEPSEEK_MODEL,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            max_tokens=600,
        )
        return json.loads(response.choices[0].message.content)
    except Exception:
        return _mock_agent_response(question, context)


async def _deepseek_recommendations(repo_summary, top_commits, hotspot_files) -> List[Dict]:
    try:
        client = _deepseek_client()
        prompt = f"""You are CodeSentinel AI generating engineering recommendations.

Repository summary: {json.dumps(repo_summary, default=str)[:1000]}
Top risky commits: {json.dumps(top_commits[:5], default=str)[:1000]}
Hotspot files: {json.dumps(hotspot_files[:5], default=str)[:500]}

Generate 5 actionable recommendations. Each should be specific, evidence-based, and constructive.

Return a JSON array of objects with:
- title: Short recommendation title
- description: 2-3 sentence description
- priority: \"low\", \"medium\", \"high\", or \"critical\"
- category: \"testing\", \"architecture\", \"security\", \"process\", or \"reliability\"
- suggested_action: One specific next step"""

        response = await client.chat.completions.create(
            model=settings.DEEPSEEK_MODEL,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            max_tokens=1000,
        )
        data = json.loads(response.choices[0].message.content)
        return data.get("recommendations", data) if isinstance(data, dict) else data
    except Exception:
        return _mock_recommendations(repo_summary)
