"""
Code Analysis API — analyze raw code for bugs, smells, security issues,
and quality problems using static heuristics + AI reasoning.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Optional
import re
import json

from app.api.auth import get_current_user
from app.agents.ai_provider import _deepseek_client, _mock_code_analysis
from app.core.config import settings
from app.models.models import User

router = APIRouter()

# ─── Schemas ──────────────────────────────────────────────────────────────────

class CodeAnalysisRequest(BaseModel):
    code: str = Field(..., min_length=10, max_length=50_000)
    filename: Optional[str] = Field(None, max_length=500)
    language: Optional[str] = Field(None, max_length=50)


class CodeIssue(BaseModel):
    line: Optional[int]
    severity: str          # critical | high | medium | low | info
    category: str          # security | bug | smell | performance | style
    title: str
    description: str
    suggestion: str


class CodeAnalysisResponse(BaseModel):
    language: str
    total_lines: int
    issues: list[CodeIssue]
    summary: str
    score: int             # 0-100  (100 = clean)
    grade: str             # A B C D F


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _detect_language(filename: Optional[str], hint: Optional[str], code: str) -> str:
    if hint:
        return hint.lower()
    if filename:
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        mapping = {
            "ts": "typescript", "tsx": "typescript",
            "js": "javascript",  "jsx": "javascript",
            "py": "python",
            "go": "go",
            "rs": "rust",
            "java": "java",
            "cs": "csharp",
            "rb": "ruby",
            "php": "php",
            "kt": "kotlin",
            "swift": "swift",
            "cpp": "cpp", "cc": "cpp", "cxx": "cpp",
            "c": "c",
            "sh": "bash",
            "sql": "sql",
        }
        if ext in mapping:
            return mapping[ext]
    # Heuristic from code content
    if re.search(r"import\s+\w+\s+from|const\s+\w+\s*[:=]|interface\s+\w+", code):
        return "typescript"
    if re.search(r"def\s+\w+\s*\(|import\s+\w+|print\(", code):
        return "python"
    if re.search(r"func\s+\w+\s*\(|:=\s*|package\s+\w+", code):
        return "go"
    if re.search(r"fn\s+\w+\s*\(|let\s+mut\s+|impl\s+", code):
        return "rust"
    if re.search(r"public\s+(class|static|void)|System\.out\.print", code):
        return "java"
    return "unknown"


def _heuristic_issues(code: str, language: str) -> list[dict]:
    """Fast pattern-based issue detection that runs before the AI call."""
    issues = []
    lines = code.splitlines()

    for i, line in enumerate(lines, start=1):
        stripped = line.strip()

        # ── Security ──────────────────────────────────────────────────────────
        # Hard-coded credentials / tokens
        if re.search(
            r'(password|passwd|secret|api_key|apikey|token|auth)\s*[:=]\s*["\'][^"\']{6,}["\']',
            stripped, re.IGNORECASE,
        ):
            issues.append({
                "line": i, "severity": "critical", "category": "security",
                "title": "Hard-coded credential",
                "description": "A credential or secret appears to be hard-coded in source code.",
                "suggestion": "Store secrets in environment variables or a secrets manager, never in source.",
            })

        # eval / exec usage
        if re.search(r'\beval\s*\(|\bexec\s*\(', stripped):
            issues.append({
                "line": i, "severity": "high", "category": "security",
                "title": "Dynamic code execution (eval/exec)",
                "description": "Use of eval() or exec() can execute arbitrary code if the input is tainted.",
                "suggestion": "Replace with explicit logic or a safe parser. Avoid dynamic evaluation.",
            })

        # SQL injection risk
        if re.search(r'(query|execute|sql)\s*\(.*\+.*\)', stripped, re.IGNORECASE):
            issues.append({
                "line": i, "severity": "critical", "category": "security",
                "title": "Potential SQL injection",
                "description": "String concatenation inside a database call may be vulnerable to SQL injection.",
                "suggestion": "Use parameterized queries or an ORM query builder instead.",
            })

        # ── Bugs ──────────────────────────────────────────────────────────────
        # == None instead of is None (Python)
        if language == "python" and re.search(r'==\s*None|!=\s*None', stripped):
            issues.append({
                "line": i, "severity": "medium", "category": "bug",
                "title": "Equality comparison with None",
                "description": "PEP 8 recommends `is None` / `is not None` for None comparisons.",
                "suggestion": "Replace `== None` with `is None` and `!= None` with `is not None`.",
            })

        # Bare except (Python)
        if language == "python" and re.search(r'^\s*except\s*:', stripped):
            issues.append({
                "line": i, "severity": "high", "category": "bug",
                "title": "Bare except clause",
                "description": "Catching all exceptions silently can hide real errors and swallow KeyboardInterrupt.",
                "suggestion": "Catch specific exception types, e.g. `except ValueError:`.",
            })

        # TODO / FIXME / HACK
        if re.search(r'\b(TODO|FIXME|HACK|XXX)\b', stripped):
            issues.append({
                "line": i, "severity": "low", "category": "smell",
                "title": f"Unresolved {re.search(r'(TODO|FIXME|HACK|XXX)', stripped).group(0)}",
                "description": f"Found a {re.search(r'(TODO|FIXME|HACK|XXX)', stripped).group(0)} comment indicating incomplete or problematic code.",
                "suggestion": "Resolve or track this in your issue tracker before merging.",
            })

        # console.log / print left in production code
        if re.search(r'\bconsole\.log\s*\(|\bprint\s*\(', stripped):
            issues.append({
                "line": i, "severity": "info", "category": "style",
                "title": "Debug output statement",
                "description": "console.log / print statements are often left behind during development.",
                "suggestion": "Remove debug output or replace with a proper logging framework.",
            })

        # Deeply nested code (more than 4 levels of indentation)
        indent = len(line) - len(line.lstrip())
        if indent >= 16 and stripped:
            issues.append({
                "line": i, "severity": "medium", "category": "smell",
                "title": "Deep nesting",
                "description": f"Code is indented {indent // 4} levels deep, which hurts readability and testability.",
                "suggestion": "Extract inner blocks into named functions or use early-return / guard clauses.",
            })

        # Magic numbers
        if re.search(r'(?<!\w)((?!0|1|-1)\d{2,})(?!\w)', stripped):
            # Only flag if it doesn't look like a constant assignment
            if not re.search(r'^[A-Z_]+\s*=', stripped):
                issues.append({
                    "line": i, "severity": "low", "category": "smell",
                    "title": "Magic number",
                    "description": "Unnamed numeric literals make code harder to understand and maintain.",
                    "suggestion": "Extract to a named constant with a descriptive name.",
                })

        # Empty catch block (JS/TS)
        if language in ("typescript", "javascript") and re.search(r'catch\s*\(\w*\)\s*\{\s*\}', stripped):
            issues.append({
                "line": i, "severity": "high", "category": "bug",
                "title": "Empty catch block",
                "description": "Silently swallowing exceptions hides errors and makes debugging difficult.",
                "suggestion": "Log the error or re-throw. Never leave a catch block empty.",
            })

        # any type usage (TypeScript)
        if language == "typescript" and re.search(r':\s*any\b|as\s+any\b', stripped):
            issues.append({
                "line": i, "severity": "medium", "category": "smell",
                "title": "TypeScript `any` type",
                "description": "Using `any` defeats TypeScript's type safety guarantees.",
                "suggestion": "Replace with a specific type, `unknown`, or a generic.",
            })

        # Long lines
        if len(line) > 120:
            issues.append({
                "line": i, "severity": "info", "category": "style",
                "title": "Long line",
                "description": f"Line is {len(line)} characters. Lines over 120 characters reduce readability.",
                "suggestion": "Break into multiple lines or extract sub-expressions.",
            })

    # Deduplicate by (line, title) — heuristics can fire multiple rules per line
    seen = set()
    deduped = []
    for iss in issues:
        key = (iss["line"], iss["title"])
        if key not in seen:
            seen.add(key)
            deduped.append(iss)

    return deduped


def _score_from_issues(issues: list[dict], total_lines: int) -> int:
    """Compute a 0-100 cleanliness score (100 = no issues)."""
    penalty = 0
    weights = {"critical": 20, "high": 10, "medium": 5, "low": 2, "info": 0}
    for iss in issues:
        penalty += weights.get(iss["severity"], 0)
    score = max(0, 100 - penalty)
    return score


def _grade(score: int) -> str:
    if score >= 90: return "A"
    if score >= 75: return "B"
    if score >= 60: return "C"
    if score >= 40: return "D"
    return "F"


# ─── AI analysis ──────────────────────────────────────────────────────────────

async def _ai_code_analysis(
    code: str,
    language: str,
    filename: Optional[str],
    heuristic_issues: list[dict],
) -> list[dict]:
    """
    Call the LLM to find issues the heuristics might miss.
    Returns a list of issue dicts — same shape as heuristic issues.
    """
    heuristic_summary = (
        f"Heuristic scan already found {len(heuristic_issues)} issues: "
        + ", ".join({i["title"] for i in heuristic_issues})
        if heuristic_issues else "Heuristic scan found no issues."
    )

    system_prompt = """\
You are an expert code reviewer and security engineer.
Analyze the provided code for ALL of the following categories:
1. Security vulnerabilities (injection, auth issues, secrets, insecure dependencies)
2. Bugs (null dereference, off-by-one, race conditions, incorrect logic)
3. Code smells (long functions, duplication, dead code, poor naming)
4. Performance issues (N+1 queries, unnecessary loops, blocking calls)
5. Missing error handling

Return ONLY a JSON object in this exact shape — no markdown, no commentary:
{
  "issues": [
    {
      "line": <integer or null>,
      "severity": "<critical|high|medium|low|info>",
      "category": "<security|bug|smell|performance|style>",
      "title": "<short title>",
      "description": "<1-2 sentence explanation>",
      "suggestion": "<concrete fix>"
    }
  ],
  "summary": "<2-3 sentence overall assessment>"
}

Do NOT repeat issues that are already listed in the heuristic summary.
Be specific. Reference exact line numbers when possible."""

    user_prompt = f"""\
Language: {language}
Filename: {filename or "unknown"}
{heuristic_summary}

Code to review:
```{language}
{code[:12_000]}
```"""

    try:
        if settings.ai_provider == "deepseek":
            client = _deepseek_client()
            model = settings.DEEPSEEK_MODEL
        elif settings.ai_provider == "openai":
            from openai import AsyncOpenAI
            client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
            model = settings.OPENAI_MODEL
        else:
            return []   # fall back to heuristics only

        response = await client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            max_tokens=2000,
            temperature=0.2,
        )
        raw = response.choices[0].message.content
        data = json.loads(raw)
        ai_issues = data.get("issues", [])
        ai_summary = data.get("summary", "")
        # Tag each AI issue so we can tell them apart in the response
        for iss in ai_issues:
            iss["source"] = "ai"
        return ai_issues, ai_summary
    except Exception:
        return [], ""


# ─── Endpoint ─────────────────────────────────────────────────────────────────

@router.post("/analyze", response_model=CodeAnalysisResponse)
async def analyze_code(
    req: CodeAnalysisRequest,
    current_user: User = Depends(get_current_user),
):
    """
    Analyze a code snippet for bugs, security issues, smells, and style problems.
    Combines fast heuristic pattern matching with AI-powered deep analysis.
    """
    language = _detect_language(req.filename, req.language, req.code)
    total_lines = req.code.count("\n") + 1

    # 1. Fast heuristic scan
    heuristic_raw = _heuristic_issues(req.code, language)

    # 2. AI deep analysis
    ai_raw, ai_summary = await _ai_code_analysis(
        req.code, language, req.filename, heuristic_raw
    )

    # 3. Merge: heuristic first, then AI additions (avoid exact-title dupes)
    heuristic_titles = {i["title"] for i in heuristic_raw}
    merged = list(heuristic_raw)
    for iss in ai_raw:
        if iss.get("title") not in heuristic_titles:
            merged.append(iss)

    # 4. Sort: critical → high → medium → low → info
    severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
    merged.sort(key=lambda x: severity_order.get(x.get("severity", "info"), 4))

    # 5. Score & grade
    score = _score_from_issues(merged, total_lines)
    grade = _grade(score)

    # 6. Build summary
    if ai_summary:
        summary = ai_summary
    elif not merged:
        summary = f"No issues found. The {language} code looks clean."
    else:
        counts = {}
        for iss in merged:
            counts[iss["severity"]] = counts.get(iss["severity"], 0) + 1
        parts = [f"{v} {k}" for k, v in counts.items()]
        summary = (
            f"Found {len(merged)} issue{'s' if len(merged) != 1 else ''} "
            f"({', '.join(parts)}) in {total_lines} lines of {language} code. "
            f"Overall score: {score}/100 (Grade {grade})."
        )

    issues = [CodeIssue(**{k: v for k, v in iss.items() if k != "source"}) for iss in merged]

    return CodeAnalysisResponse(
        language=language,
        total_lines=total_lines,
        issues=issues,
        summary=summary,
        score=score,
        grade=grade,
    )
