"""
Work Done Today API
Returns a summary of all activity in a repository for a given date
(defaults to today in UTC). Groups activity into commits, pull requests,
and a natural-language AI digest.

Also exposes POST /{repo_id}/email  which generates a ready-to-send
HTML+plain-text email from the day's activity and optionally sends it
via SMTP (if SMTP credentials are configured).
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timezone, timedelta, date as date_type
from typing import Optional
from pydantic import BaseModel, EmailStr
import textwrap

from app.core.database import get_db
from app.models.models import (
    Repository, Commit, PullRequest,
)
from app.api.auth import get_current_user
from app.models.models import User
from app.core.config import settings

router = APIRouter()


# ── helpers ───────────────────────────────────────────────────────────────────

def _day_window(day: date_type):
    """Return (start, end) UTC datetimes that bracket the given calendar day."""
    start = datetime(day.year, day.month, day.day, 0, 0, 0, tzinfo=timezone.utc)
    end   = start + timedelta(days=1)
    return start, end


def _risk_label(score: Optional[float]) -> str:
    if score is None:        return "unknown"
    if score >= 81:          return "critical"
    if score >= 61:          return "high"
    if score >= 41:          return "medium"
    if score >= 21:          return "low"
    return "very_low"


def _commit_dict(c: Commit) -> dict:
    return {
        "id":             c.id,
        "sha":            c.sha,
        "short_sha":      c.short_sha,
        "message":        c.message,
        "message_summary": c.message_summary,
        "author_name":    c.author_name,
        "author_login":   c.author_login,
        "author_avatar":  c.author_avatar,
        "committed_at":   c.committed_at.isoformat(),
        "files_changed":  c.files_changed,
        "lines_added":    c.lines_added,
        "lines_removed":  c.lines_removed,
        "risk_score":     c.risk_score,
        "risk_level":     c.risk_level or _risk_label(c.risk_score),
        "is_bug_inducing": c.is_bug_inducing,
        "ai_summary":     c.ai_summary,
    }


def _pr_dict(p: PullRequest) -> dict:
    return {
        "id":               p.id,
        "github_pr_number": p.github_pr_number,
        "title":            p.title,
        "author_login":     p.author_login,
        "author_avatar":    p.author_avatar,
        "state":            p.state,
        "is_merged":        p.is_merged,
        "source_branch":    p.source_branch,
        "target_branch":    p.target_branch,
        "files_changed":    p.files_changed,
        "lines_added":      p.lines_added,
        "lines_removed":    p.lines_removed,
        "risk_score":       p.risk_score,
        "risk_level":       p.risk_level or _risk_label(p.risk_score),
        "ai_summary":       p.ai_summary,
        "created_at":       p.created_at.isoformat(),
        "merged_at":        p.merged_at.isoformat() if p.merged_at else None,
    }


async def _ai_digest(
    repo_name: str,
    day: date_type,
    commits: list[dict],
    prs: list[dict],
    language: Optional[str],
) -> str:
    """
    Generate a short natural-language digest of the day's work using the
    configured AI provider. Falls back to a template summary on any error.
    """
    if not commits and not prs:
        return f"No activity recorded in **{repo_name}** on {day.isoformat()}."

    commit_lines = "\n".join(
        f"- [{c['short_sha']}] {c['message_summary'] or c['message'][:80]}"
        f"  (+{c['lines_added']} -{c['lines_removed']}, risk {c['risk_score'] or 'n/a'})"
        for c in commits[:15]
    )
    pr_lines = "\n".join(
        f"- PR #{p['github_pr_number']}: {p['title'][:80]}"
        f"  (state: {p['state']}, {'merged' if p['is_merged'] else 'open'},"
        f"  risk {p['risk_score'] or 'n/a'})"
        for p in prs[:8]
    )

    prompt_system = """\
You are CommitLens, an AI engineering assistant.
Summarise the day's development activity in a friendly, informative paragraph.
Focus on: what changed, the main themes, notable risks, and overall momentum.
Keep it to 4–6 sentences. Use plain text — no markdown, no bullet points."""

    prompt_user = f"""\
Repository: {repo_name}
Language: {language or "unknown"}
Date: {day.isoformat()}

Commits ({len(commits)}):
{commit_lines or "None"}

Pull Requests ({len(prs)}):
{pr_lines or "None"}

Write the daily work summary now."""

    try:
        if settings.ai_provider in ("deepseek", "openai"):
            if settings.ai_provider == "deepseek":
                from app.agents.ai_provider import _deepseek_client
                client = _deepseek_client()
                model  = settings.DEEPSEEK_MODEL
            else:
                from openai import AsyncOpenAI
                client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
                model  = settings.OPENAI_MODEL

            response = await client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": prompt_system},
                    {"role": "user",   "content": prompt_user},
                ],
                max_tokens=300,
                temperature=0.4,
            )
            return response.choices[0].message.content.strip()
    except Exception:
        pass

    # Template fallback
    total_lines = sum(c["lines_added"] + c["lines_removed"] for c in commits)
    high_risk   = [c for c in commits if (c["risk_score"] or 0) >= 61]
    return (
        f"On {day.isoformat()}, {len(commits)} commit{'s' if len(commits)!=1 else ''} "
        f"{'were' if len(commits)!=1 else 'was'} pushed to {repo_name}, "
        f"changing {total_lines:,} lines across "
        f"{sum(c['files_changed'] for c in commits)} files. "
        + (f"{len(high_risk)} commit{'s' if len(high_risk)!=1 else ''} carried high or critical risk. " if high_risk else "")
        + (f"{len(prs)} pull request{'s' if len(prs)!=1 else ''} {'were' if len(prs)!=1 else 'was'} active." if prs else "")
    )


# ── endpoint ──────────────────────────────────────────────────────────────────

@router.get("/{repo_id}")
async def get_work_done(
    repo_id: str,
    date: Optional[str] = Query(
        None,
        description="Calendar date to summarise (YYYY-MM-DD). Defaults to today (UTC).",
        pattern=r"^\d{4}-\d{2}-\d{2}$",
    ),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Return a summary of everything that happened in the repository on a given day.
    Includes commits, pull requests, per-author breakdowns, risk stats, and an
    AI-generated digest of the day's work.
    """
    # Resolve repository and verify ownership
    repo_result = await db.execute(
        select(Repository).where(
            Repository.id == repo_id,
            Repository.owner_id == current_user.id,
        )
    )
    repo = repo_result.scalar_one_or_none()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")

    # Resolve date
    try:
        day = date_type.fromisoformat(date) if date else datetime.now(timezone.utc).date()
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD.")

    start, end = _day_window(day)
    is_today = (day == datetime.now(timezone.utc).date())

    # ── Fetch commits ────────────────────────────────────────────────────────
    commits_result = await db.execute(
        select(Commit)
        .where(
            Commit.repository_id == repo_id,
            Commit.committed_at  >= start,
            Commit.committed_at  <  end,
        )
        .order_by(Commit.committed_at.desc())
    )
    commits = commits_result.scalars().all()
    commit_dicts = [_commit_dict(c) for c in commits]

    # ── Fetch pull requests active on this day ───────────────────────────────
    prs_result = await db.execute(
        select(PullRequest)
        .where(
            PullRequest.repository_id == repo_id,
            PullRequest.created_at >= start - timedelta(days=30),  # opened within last 30 days
            PullRequest.created_at <  end,
        )
        .order_by(PullRequest.created_at.desc())
        .limit(20)
    )
    # Also grab any PRs merged today
    merged_result = await db.execute(
        select(PullRequest)
        .where(
            PullRequest.repository_id == repo_id,
            PullRequest.merged_at >= start,
            PullRequest.merged_at <  end,
        )
    )
    merged_today = merged_result.scalars().all()

    # Opened or updated today
    opened_prs = prs_result.scalars().all()
    opened_today   = [p for p in opened_prs
                      if p.created_at >= start and p.created_at < end]
    merged_today_set = {p.id for p in merged_today}

    pr_dicts        = [_pr_dict(p) for p in opened_prs]
    merged_pr_dicts = [_pr_dict(p) for p in merged_today]

    # ── Per-author breakdown ─────────────────────────────────────────────────
    author_map: dict[str, dict] = {}
    for c in commits:
        key = c.author_login or c.author_name
        if key not in author_map:
            author_map[key] = {
                "login":        c.author_login,
                "name":         c.author_name,
                "avatar":       c.author_avatar,
                "commits":      0,
                "lines_added":  0,
                "lines_removed":0,
                "files_changed":0,
                "risky_commits":0,
                "risk_scores":  [],
            }
        author_map[key]["commits"]       += 1
        author_map[key]["lines_added"]   += c.lines_added
        author_map[key]["lines_removed"] += c.lines_removed
        author_map[key]["files_changed"] += c.files_changed
        if c.risk_score and c.risk_score >= 61:
            author_map[key]["risky_commits"] += 1
        if c.risk_score:
            author_map[key]["risk_scores"].append(c.risk_score)

    authors = []
    for a in sorted(author_map.values(), key=lambda x: x["commits"], reverse=True):
        scores = a.pop("risk_scores")
        a["avg_risk_score"] = round(sum(scores) / len(scores), 1) if scores else None
        authors.append(a)

    # ── Risk summary ─────────────────────────────────────────────────────────
    risk_scores      = [c.risk_score for c in commits if c.risk_score is not None]
    avg_risk         = round(sum(risk_scores) / len(risk_scores), 1) if risk_scores else None
    max_risk         = round(max(risk_scores), 1) if risk_scores else None
    high_risk_count  = sum(1 for s in risk_scores if s >= 61)
    bug_inducing     = [_commit_dict(c) for c in commits if c.is_bug_inducing]

    total_lines_added   = sum(c.lines_added   for c in commits)
    total_lines_removed = sum(c.lines_removed for c in commits)
    total_files         = sum(c.files_changed for c in commits)

    # ── AI digest ────────────────────────────────────────────────────────────
    all_prs_for_digest = list({p.id: p for p in list(opened_prs) + list(merged_today)}.values())
    digest = await _ai_digest(
        repo.full_name,
        day,
        commit_dicts,
        [_pr_dict(p) for p in all_prs_for_digest],
        repo.language,
    )

    return {
        "repository":   repo.full_name,
        "language":     repo.language,
        "date":         day.isoformat(),
        "is_today":     is_today,

        # ── Headline numbers ─────────────────────────────────────────────────
        "stats": {
            "total_commits":     len(commits),
            "total_lines_added": total_lines_added,
            "total_lines_removed": total_lines_removed,
            "total_files_changed": total_files,
            "prs_opened_today":  len(opened_today),
            "prs_merged_today":  len(merged_today),
            "avg_risk_score":    avg_risk,
            "max_risk_score":    max_risk,
            "high_risk_commits": high_risk_count,
            "bug_inducing_commits": len(bug_inducing),
            "active_authors":    len(authors),
        },

        # ── Detail lists ─────────────────────────────────────────────────────
        "commits":        commit_dicts,
        "prs_opened":     [_pr_dict(p) for p in opened_today],
        "prs_merged":     merged_pr_dicts,
        "authors":        authors,
        "bug_inducing":   bug_inducing,

        # ── AI digest ────────────────────────────────────────────────────────
        "digest": digest,
    }


# ── Email generation & sending ────────────────────────────────────────────────

class EmailRequest(BaseModel):
    date: Optional[str] = None           # YYYY-MM-DD, defaults to today
    recipient_email: Optional[str] = None  # if provided AND SMTP configured, send it
    recipient_name:  Optional[str] = None
    sender_name:     Optional[str] = "CommitLens"


def _risk_color_hex(score: Optional[float]) -> str:
    if score is None: return "#6b7280"
    if score >= 81:   return "#ef4444"
    if score >= 61:   return "#f97316"
    if score >= 41:   return "#eab308"
    if score >= 21:   return "#3b82f6"
    return "#22c55e"


def _risk_label_short(score: Optional[float]) -> str:
    if score is None: return "N/A"
    if score >= 81:   return "CRITICAL"
    if score >= 61:   return "HIGH"
    if score >= 41:   return "MEDIUM"
    if score >= 21:   return "LOW"
    return "VERY LOW"


async def _ai_email_body(
    repo_name: str,
    day: date_type,
    digest: str,
    commits: list[dict],
    prs_opened: list[dict],
    prs_merged: list[dict],
    authors: list[dict],
    stats: dict,
    language: Optional[str],
    recipient_name: Optional[str],
) -> dict[str, str]:
    """
    Ask the LLM to write a polished email subject + plain-text body.
    Returns {"subject": ..., "body_text": ..., "body_html": ...}.
    Falls back to a template if the AI call fails.
    """
    commit_lines = "\n".join(
        f"  • [{c['short_sha']}] {c['message_summary'] or c['message'][:80]}"
        f" — risk {c['risk_score'] or 'n/a'}/100"
        + (" ⚠ BUG RISK" if c.get("is_bug_inducing") else "")
        for c in commits[:12]
    )
    pr_lines = "\n".join(
        f"  • {'[MERGED] ' if p['is_merged'] else '[OPENED] '}"
        f"PR #{p['github_pr_number']}: {p['title'][:70]}"
        for p in (prs_merged + prs_opened)[:8]
    )
    author_lines = "\n".join(
        f"  • {a['name']} — {a['commits']} commit(s),"
        f" +{a['lines_added']}/-{a['lines_removed']} lines"
        + (f", avg risk {a['avg_risk_score']}/100" if a['avg_risk_score'] else "")
        for a in authors
    )

    greeting = f"Hi {recipient_name}," if recipient_name else "Hello,"

    system_prompt = """\
You are CommitLens, an AI engineering assistant writing a daily development update email.
Write a professional, friendly email that a team lead or manager would want to read.
Structure: greeting, 1-paragraph executive summary, key highlights, risks to watch, closing.
Keep the total email under 350 words. Plain text only — no markdown, no HTML tags.
Return JSON with two keys: "subject" (email subject line) and "body" (the email text).
The subject should be concise, e.g. "Daily Update: repo-name — 5 commits, risk: HIGH"."""

    user_prompt = f"""\
Recipient greeting: {greeting}
Repository: {repo_name}
Language: {language or "unknown"}
Date: {day.strftime("%A, %B %d %Y")}
AI summary: {digest}

Stats:
  Total commits: {stats['total_commits']}
  Lines added: +{stats['total_lines_added']} / removed: -{stats['total_lines_removed']}
  Files changed: {stats['total_files_changed']}
  PRs opened: {stats['prs_opened_today']}  |  PRs merged: {stats['prs_merged_today']}
  Avg risk score: {stats['avg_risk_score'] or 'n/a'}/100
  High-risk commits: {stats['high_risk_commits']}
  Bug-inducing commits: {stats['bug_inducing_commits']}
  Active authors: {stats['active_authors']}

Commits:
{commit_lines or '  None'}

Pull Requests:
{pr_lines or '  None'}

Authors:
{author_lines or '  None'}

Write the email now."""

    try:
        if settings.ai_provider in ("deepseek", "openai"):
            if settings.ai_provider == "deepseek":
                from app.agents.ai_provider import _deepseek_client
                client = _deepseek_client()
                model  = settings.DEEPSEEK_MODEL
            else:
                from openai import AsyncOpenAI
                client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
                model  = settings.OPENAI_MODEL

            response = await client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user",   "content": user_prompt},
                ],
                response_format={"type": "json_object"},
                max_tokens=600,
                temperature=0.4,
            )
            import json
            data = json.loads(response.choices[0].message.content)
            subject   = data.get("subject", f"Daily Update: {repo_name} — {day.isoformat()}")
            body_text = data.get("body", "").strip()
            return {"subject": subject, "body_text": body_text}
    except Exception:
        pass

    # ── Template fallback ─────────────────────────────────────────────────────
    risk_note = ""
    if (stats["avg_risk_score"] or 0) >= 61:
        risk_note = f" ⚠ {stats['high_risk_commits']} high-risk commit(s) require attention."
    elif (stats["avg_risk_score"] or 0) >= 41:
        risk_note = f" {stats['high_risk_commits']} commit(s) carry medium risk."

    subject = (
        f"Daily Update: {repo_name} — "
        f"{stats['total_commits']} commit(s), "
        f"risk: {_risk_label_short(stats['avg_risk_score'])}"
    )
    body_text = textwrap.dedent(f"""\
        {greeting}

        Here is your daily development update for {repo_name} ({day.strftime("%A, %B %d %Y")}).

        SUMMARY
        -------
        {digest}

        KEY NUMBERS
        -----------
        • Commits pushed   : {stats['total_commits']}
        • Lines changed    : +{stats['total_lines_added']:,} / -{stats['total_lines_removed']:,}
        • Files changed    : {stats['total_files_changed']}
        • PRs opened       : {stats['prs_opened_today']}
        • PRs merged       : {stats['prs_merged_today']}
        • Avg risk score   : {stats['avg_risk_score'] or 'N/A'}/100
        • Active authors   : {stats['active_authors']}
        {risk_note}

        COMMITS
        -------
        {commit_lines or '  No commits on this day.'}

        PULL REQUESTS
        -------------
        {pr_lines or '  No pull request activity on this day.'}

        AUTHORS
        -------
        {author_lines or '  No author activity recorded.'}

        ---
        Generated by CommitLens · AI-Powered Repository Intelligence
    """).strip()

    return {"subject": subject, "body_text": body_text}


def _build_html_email(
    subject: str,
    body_text: str,
    repo_name: str,
    day: date_type,
    stats: dict,
    commits: list[dict],
    prs_merged: list[dict],
    prs_opened: list[dict],
    authors: list[dict],
    digest: str,
) -> str:
    """Build a styled HTML email from the structured data."""
    avg_risk = stats.get("avg_risk_score")
    risk_color = _risk_color_hex(avg_risk)
    risk_label = _risk_label_short(avg_risk)

    def stat_cell(label: str, value: str, color: str = "#e2e8f0") -> str:
        return (
            f'<td style="padding:12px 16px;text-align:center;border-right:1px solid #334155;">'
            f'<div style="font-size:22px;font-weight:800;color:{color};">{value}</div>'
            f'<div style="font-size:11px;color:#94a3b8;margin-top:3px;">{label}</div>'
            f'</td>'
        )

    def commit_row(c: dict) -> str:
        rc = _risk_color_hex(c.get("risk_score"))
        bug_badge = (
            '<span style="background:#ef444420;color:#ef4444;border:1px solid #ef444450;'
            'padding:1px 6px;border-radius:4px;font-size:10px;margin-left:6px;">BUG RISK</span>'
            if c.get("is_bug_inducing") else ""
        )
        msg = (c.get("message_summary") or c.get("message",""))[:80]
        return (
            f'<tr style="border-bottom:1px solid #1e293b;">'
            f'<td style="padding:8px 12px;font-family:monospace;font-size:12px;color:#94a3b8;">{c["short_sha"]}</td>'
            f'<td style="padding:8px 12px;font-size:13px;color:#e2e8f0;">{msg}{bug_badge}</td>'
            f'<td style="padding:8px 12px;font-size:12px;color:#64748b;">{c.get("author_name","")}</td>'
            f'<td style="padding:8px 12px;text-align:right;">'
            f'<span style="color:{rc};font-weight:700;font-size:12px;">{c.get("risk_score","—")}/100</span>'
            f'</td>'
            f'</tr>'
        )

    def pr_row(p: dict, variant: str) -> str:
        badge_color = "#a855f7" if variant == "merged" else "#22c55e"
        badge_label = "MERGED" if variant == "merged" else "OPENED"
        return (
            f'<tr style="border-bottom:1px solid #1e293b;">'
            f'<td style="padding:8px 12px;font-size:12px;color:#94a3b8;font-family:monospace;">#{p["github_pr_number"]}</td>'
            f'<td style="padding:8px 12px;font-size:13px;color:#e2e8f0;">{p["title"][:70]}</td>'
            f'<td style="padding:8px 12px;">'
            f'<span style="background:{badge_color}20;color:{badge_color};border:1px solid {badge_color}50;'
            f'padding:2px 8px;border-radius:4px;font-size:11px;font-weight:700;">{badge_label}</span>'
            f'</td>'
            f'</tr>'
        )

    commits_html   = "\n".join(commit_row(c) for c in commits[:10]) or \
        '<tr><td colspan="4" style="padding:16px;text-align:center;color:#64748b;">No commits on this day.</td></tr>'

    all_prs = [(p,"merged") for p in prs_merged] + [(p,"opened") for p in prs_opened]
    prs_html = "\n".join(pr_row(p, v) for p, v in all_prs[:8]) or \
        '<tr><td colspan="3" style="padding:16px;text-align:center;color:#64748b;">No PR activity.</td></tr>'

    plain_lines = body_text.replace("\n", "<br>")

    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>{subject}</title></head>
<body style="margin:0;padding:0;background:#0f172a;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;">
<div style="max-width:640px;margin:32px auto;border-radius:12px;overflow:hidden;border:1px solid #1e293b;">

  <!-- Header -->
  <div style="background:linear-gradient(135deg,#1e293b 0%,#0f172a 100%);padding:28px 32px;">
    <div style="display:flex;align-items:center;gap:10px;margin-bottom:4px;">
      <span style="font-size:20px;">🔍</span>
      <span style="color:#94a3b8;font-size:13px;font-weight:600;letter-spacing:.05em;">COMMITLENS</span>
    </div>
    <h1 style="margin:0;color:#f1f5f9;font-size:22px;font-weight:800;line-height:1.3;">
      Daily Development Update
    </h1>
    <p style="margin:6px 0 0;color:#64748b;font-size:13px;">
      {repo_name} &nbsp;·&nbsp; {day.strftime("%A, %B %d, %Y")}
    </p>
  </div>

  <!-- Risk banner -->
  <div style="background:{risk_color}18;border-top:3px solid {risk_color};padding:14px 32px;
              display:flex;align-items:center;gap:12px;">
    <div style="color:{risk_color};font-size:28px;font-weight:900;">{avg_risk or "N/A"}</div>
    <div>
      <div style="color:{risk_color};font-weight:700;font-size:13px;">
        {risk_label} RISK
      </div>
      <div style="color:#64748b;font-size:12px;">Average risk score across today's commits</div>
    </div>
    <div style="margin-left:auto;text-align:right;">
      <div style="color:#f1f5f9;font-size:18px;font-weight:800;">{stats['total_commits']}</div>
      <div style="color:#64748b;font-size:11px;">commits</div>
    </div>
  </div>

  <!-- Stats row -->
  <table width="100%" cellpadding="0" cellspacing="0"
         style="background:#1e293b;border-bottom:1px solid #334155;">
    <tr>
      {stat_cell("Lines Added",   f"+{stats['total_lines_added']:,}", "#22c55e")}
      {stat_cell("Lines Removed", f"-{stats['total_lines_removed']:,}", "#ef4444")}
      {stat_cell("Files Changed", str(stats['total_files_changed']))}
      {stat_cell("PRs Merged",    str(stats['prs_merged_today']), "#a855f7")}
      <td style="padding:12px 16px;text-align:center;">
        <div style="font-size:22px;font-weight:800;color:#f97316;">{stats['high_risk_commits']}</div>
        <div style="font-size:11px;color:#94a3b8;margin-top:3px;">High Risk</div>
      </td>
    </tr>
  </table>

  <div style="padding:28px 32px;background:#0f172a;">

    <!-- AI Summary -->
    <h2 style="margin:0 0 10px;color:#f1f5f9;font-size:15px;font-weight:700;">
      🤖 AI Summary
    </h2>
    <div style="background:#1e293b;border-left:3px solid #6366f1;border-radius:0 8px 8px 0;
                padding:14px 16px;color:#cbd5e1;font-size:13px;line-height:1.65;margin-bottom:24px;">
      {digest}
    </div>

    <!-- Commits -->
    <h2 style="margin:0 0 10px;color:#f1f5f9;font-size:15px;font-weight:700;">
      📝 Commits
    </h2>
    <table width="100%" cellpadding="0" cellspacing="0"
           style="background:#1e293b;border-radius:8px;overflow:hidden;margin-bottom:24px;
                  border:1px solid #334155;">
      <thead>
        <tr style="background:#334155;">
          <th style="padding:8px 12px;text-align:left;font-size:11px;color:#94a3b8;font-weight:600;">SHA</th>
          <th style="padding:8px 12px;text-align:left;font-size:11px;color:#94a3b8;font-weight:600;">MESSAGE</th>
          <th style="padding:8px 12px;text-align:left;font-size:11px;color:#94a3b8;font-weight:600;">AUTHOR</th>
          <th style="padding:8px 12px;text-align:right;font-size:11px;color:#94a3b8;font-weight:600;">RISK</th>
        </tr>
      </thead>
      <tbody>{commits_html}</tbody>
    </table>

    <!-- Pull Requests -->
    <h2 style="margin:0 0 10px;color:#f1f5f9;font-size:15px;font-weight:700;">
      🔀 Pull Requests
    </h2>
    <table width="100%" cellpadding="0" cellspacing="0"
           style="background:#1e293b;border-radius:8px;overflow:hidden;margin-bottom:24px;
                  border:1px solid #334155;">
      <thead>
        <tr style="background:#334155;">
          <th style="padding:8px 12px;text-align:left;font-size:11px;color:#94a3b8;font-weight:600;">#</th>
          <th style="padding:8px 12px;text-align:left;font-size:11px;color:#94a3b8;font-weight:600;">TITLE</th>
          <th style="padding:8px 12px;text-align:left;font-size:11px;color:#94a3b8;font-weight:600;">STATUS</th>
        </tr>
      </thead>
      <tbody>{prs_html}</tbody>
    </table>

  </div>

  <!-- Footer -->
  <div style="background:#1e293b;padding:16px 32px;text-align:center;border-top:1px solid #334155;">
    <p style="margin:0;color:#475569;font-size:11px;">
      Generated by <strong style="color:#6366f1;">CommitLens</strong>
      &nbsp;·&nbsp; AI-Powered Repository Intelligence
      &nbsp;·&nbsp; {day.isoformat()}
    </p>
  </div>

</div>
</body>
</html>"""


async def _send_smtp(
    to_email: str,
    to_name: Optional[str],
    subject: str,
    body_text: str,
    body_html: str,
    from_name: str,
) -> bool:
    """
    Send the email via SMTP using settings.SMTP_* config values.
    Returns True on success, False on failure.
    """
    import smtplib
    from email.mime.multipart import MIMEMultipart
    from email.mime.text import MIMEText

    smtp_host = getattr(settings, "SMTP_HOST", "")
    smtp_port = int(getattr(settings, "SMTP_PORT", 587))
    smtp_user = getattr(settings, "SMTP_USER", "")
    smtp_pass = getattr(settings, "SMTP_PASSWORD", "")
    from_addr = getattr(settings, "SMTP_FROM_EMAIL", smtp_user)

    if not smtp_host or not smtp_user:
        return False

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"]    = f"{from_name} <{from_addr}>"
        msg["To"]      = f"{to_name} <{to_email}>" if to_name else to_email

        msg.attach(MIMEText(body_text, "plain", "utf-8"))
        msg.attach(MIMEText(body_html, "html",  "utf-8"))

        with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
            server.ehlo()
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.sendmail(from_addr, [to_email], msg.as_string())
        return True
    except Exception:
        return False


@router.post("/{repo_id}/email")
async def generate_email(
    repo_id: str,
    req: EmailRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Generate (and optionally send) a daily work-done email for a repository.

    Always returns the generated subject, plain-text body, and HTML body.
    If `recipient_email` is provided AND SMTP is configured in the backend
    settings, also attempts to send the email and reports success/failure.
    """
    # Resolve repository
    repo_result = await db.execute(
        select(Repository).where(
            Repository.id == repo_id,
            Repository.owner_id == current_user.id,
        )
    )
    repo = repo_result.scalar_one_or_none()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")

    # Resolve date
    try:
        day = date_type.fromisoformat(req.date) if req.date else datetime.now(timezone.utc).date()
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD.")

    start, end = _day_window(day)

    # Fetch the same data as get_work_done
    commits_result = await db.execute(
        select(Commit)
        .where(Commit.repository_id == repo_id,
               Commit.committed_at >= start, Commit.committed_at < end)
        .order_by(Commit.committed_at.desc())
    )
    commits = [_commit_dict(c) for c in commits_result.scalars().all()]

    opened_result = await db.execute(
        select(PullRequest)
        .where(PullRequest.repository_id == repo_id,
               PullRequest.created_at >= start, PullRequest.created_at < end)
    )
    prs_opened = [_pr_dict(p) for p in opened_result.scalars().all()]

    merged_result = await db.execute(
        select(PullRequest)
        .where(PullRequest.repository_id == repo_id,
               PullRequest.merged_at >= start, PullRequest.merged_at < end)
    )
    prs_merged = [_pr_dict(p) for p in merged_result.scalars().all()]

    # Author aggregation
    author_map: dict[str, dict] = {}
    for c in commits:
        key = c["author_login"] or c["author_name"]
        if key not in author_map:
            author_map[key] = {
                "name": c["author_name"], "login": c["author_login"],
                "commits": 0, "lines_added": 0, "lines_removed": 0,
                "files_changed": 0, "risk_scores": [],
            }
        author_map[key]["commits"]       += 1
        author_map[key]["lines_added"]   += c["lines_added"]
        author_map[key]["lines_removed"] += c["lines_removed"]
        author_map[key]["files_changed"] += c["files_changed"]
        if c["risk_score"]: author_map[key]["risk_scores"].append(c["risk_score"])

    authors: list[dict] = []
    for a in sorted(author_map.values(), key=lambda x: x["commits"], reverse=True):
        sc = a.pop("risk_scores")
        a["avg_risk_score"] = round(sum(sc)/len(sc), 1) if sc else None
        authors.append(a)

    # Build stats
    risk_scores = [c["risk_score"] for c in commits if c["risk_score"] is not None]
    stats = {
        "total_commits":        len(commits),
        "total_lines_added":    sum(c["lines_added"]   for c in commits),
        "total_lines_removed":  sum(c["lines_removed"] for c in commits),
        "total_files_changed":  sum(c["files_changed"] for c in commits),
        "prs_opened_today":     len(prs_opened),
        "prs_merged_today":     len(prs_merged),
        "avg_risk_score":       round(sum(risk_scores)/len(risk_scores),1) if risk_scores else None,
        "max_risk_score":       round(max(risk_scores),1) if risk_scores else None,
        "high_risk_commits":    sum(1 for s in risk_scores if s >= 61),
        "bug_inducing_commits": sum(1 for c in commits if c["is_bug_inducing"]),
        "active_authors":       len(authors),
    }

    # AI digest (reuse)
    digest = await _ai_digest(repo.full_name, day, commits, prs_opened + prs_merged, repo.language)

    # AI email body
    email_parts = await _ai_email_body(
        repo_name      = repo.full_name,
        day            = day,
        digest         = digest,
        commits        = commits,
        prs_opened     = prs_opened,
        prs_merged     = prs_merged,
        authors        = authors,
        stats          = stats,
        language       = repo.language,
        recipient_name = req.recipient_name,
    )

    subject   = email_parts["subject"]
    body_text = email_parts["body_text"]
    body_html = _build_html_email(
        subject    = subject,
        body_text  = body_text,
        repo_name  = repo.full_name,
        day        = day,
        stats      = stats,
        commits    = commits,
        prs_merged = prs_merged,
        prs_opened = prs_opened,
        authors    = authors,
        digest     = digest,
    )

    # Attempt send if requested
    sent      = False
    send_error: Optional[str] = None
    if req.recipient_email:
        sent = await _send_smtp(
            to_email  = req.recipient_email,
            to_name   = req.recipient_name,
            subject   = subject,
            body_text = body_text,
            body_html = body_html,
            from_name = req.sender_name or "CommitLens",
        )
        if not sent:
            send_error = (
                "SMTP is not configured on this server. Copy the email below and send it manually."
            )

    return {
        "subject":    subject,
        "body_text":  body_text,
        "body_html":  body_html,
        "date":       day.isoformat(),
        "repository": repo.full_name,
        "sent":       sent,
        "send_error": send_error,
        "stats":      stats,
    }
