"""
CodeSentinel AI — Risk Scoring Engine
Explainable, weighted heuristic risk scoring for commits and PRs.
"""
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
import math
import re


# Critical file patterns that warrant elevated risk scores
CRITICAL_FILE_PATTERNS = [
    # Authentication & authorization
    r"auth", r"login", r"oauth", r"jwt", r"session", r"password", r"credential",
    r"permission", r"role", r"access_control", r"acl",
    # Payment & financial
    r"payment", r"billing", r"transaction", r"stripe", r"checkout", r"invoice",
    r"subscription", r"wallet", r"price", r"charge",
    # Security
    r"security", r"crypto", r"encrypt", r"hash", r"ssl", r"tls", r"cert",
    r"secret", r"token", r"key", r"signature",
    # Database
    r"migration", r"schema", r"model", r"database", r"db_", r"_db",
    r"seed", r"fixture",
    # Configuration
    r"config", r"settings", r"env", r"\.env",
    # Infrastructure
    r"deploy", r"docker", r"kubernetes", r"k8s", r"nginx", r"proxy",
    r"pipeline", r"ci", r"cd",
]

# Bug-fix patterns in commit messages
BUG_FIX_PATTERNS = [
    r"\bfix\b", r"\bbug\b", r"\bhotfix\b", r"\bpatch\b", r"\brevert\b",
    r"\bregression\b", r"\bcrash\b", r"\berror\b", r"\bfailure\b",
    r"\bbroken\b", r"\brescue\b", r"\brollback\b", r"closes?\s+#\d+",
    r"resolves?\s+#\d+", r"fixes?\s+#\d+",
]

# Test file patterns
TEST_FILE_PATTERNS = [
    r"test_", r"_test\.", r"\.test\.", r"\.spec\.", r"__tests__",
    r"/tests/", r"/test/", r"/spec/", r"_spec\.",
]


@dataclass
class RiskFactor:
    name: str
    description: str
    score: float        # 0-100
    weight: float       # percentage of total score
    contribution: float = field(init=False)

    def __post_init__(self):
        self.contribution = self.score * self.weight


@dataclass
class RiskAnalysisResult:
    overall_score: float
    risk_level: str
    confidence: str
    factors: List[RiskFactor]
    explanation: str
    is_bug_inducing: bool
    bug_confidence: str
    summary_points: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "overall_score": round(self.overall_score, 1),
            "risk_level": self.risk_level,
            "confidence": self.confidence,
            "is_bug_inducing": self.is_bug_inducing,
            "bug_confidence": self.bug_confidence,
            "explanation": self.explanation,
            "summary_points": self.summary_points,
            "factors": [
                {
                    "name": f.name,
                    "description": f.description,
                    "score": round(f.score, 1),
                    "weight": f.weight,
                    "contribution": round(f.contribution, 1),
                }
                for f in self.factors
            ],
        }


def score_to_level(score: float) -> str:
    if score <= 20:
        return "very_low"
    elif score <= 40:
        return "low"
    elif score <= 60:
        return "medium"
    elif score <= 80:
        return "high"
    else:
        return "critical"


def score_to_confidence(factors_count: int, data_completeness: float) -> str:
    """Estimate confidence in the score based on how much data was available."""
    score = factors_count * 10 + data_completeness * 50
    if score >= 70:
        return "high"
    elif score >= 40:
        return "medium"
    return "low"


def is_critical_file(filename: str) -> bool:
    filename_lower = filename.lower()
    return any(re.search(pattern, filename_lower) for pattern in CRITICAL_FILE_PATTERNS)


def is_test_file(filename: str) -> bool:
    filename_lower = filename.lower()
    return any(re.search(pattern, filename_lower) for pattern in TEST_FILE_PATTERNS)


def has_test_changes(files: List[str]) -> bool:
    return any(is_test_file(f) for f in files)


def is_bug_fix_message(message: str) -> bool:
    msg_lower = message.lower()
    return any(re.search(pattern, msg_lower) for pattern in BUG_FIX_PATTERNS)


def calculate_commit_size_score(lines_added: int, lines_removed: int, files_changed: int) -> float:
    """Score based on the size/scope of changes. Larger = riskier."""
    total_lines = lines_added + lines_removed

    # Lines score: 0-100 based on exponential curve
    lines_score = min(100, 20 * math.log1p(total_lines / 10)) if total_lines > 0 else 0

    # Files score: 0-100
    files_score = min(100, 15 * math.log1p(files_changed)) if files_changed > 0 else 0

    # Combined: weighted 70% lines, 30% files
    return lines_score * 0.7 + files_score * 0.3


def calculate_file_criticality_score(files: List[str]) -> float:
    """Score based on how critical the changed files are."""
    if not files:
        return 0

    critical_count = sum(1 for f in files if is_critical_file(f))
    critical_ratio = critical_count / len(files)

    if critical_ratio == 0:
        return 5  # base score for non-critical changes
    elif critical_ratio <= 0.25:
        return 35
    elif critical_ratio <= 0.5:
        return 60
    elif critical_ratio <= 0.75:
        return 80
    else:
        return 95


def calculate_historical_instability_score(
    file_bug_fix_counts: Dict[str, int],
    file_commit_counts: Dict[str, int],
    files: List[str],
) -> float:
    """Score based on how historically unstable the changed files are."""
    if not files:
        return 0

    scores = []
    for f in files:
        bug_fixes = file_bug_fix_counts.get(f, 0)
        commits = file_commit_counts.get(f, 1)

        # Files with many bug fixes relative to their commit count are risky
        bug_ratio = bug_fixes / max(commits, 1)
        file_score = min(100, bug_ratio * 200 + min(40, commits * 2))
        scores.append(file_score)

    return sum(scores) / len(scores) if scores else 0


def calculate_test_coverage_score(files: List[str], message: str) -> float:
    """Infer test coverage signal. Low test coverage = higher risk."""
    has_tests = has_test_changes(files)

    non_test_files = [f for f in files if not is_test_file(f)]

    if not non_test_files:
        return 5  # Only test files changed — very low risk

    if has_tests:
        return 20  # Has some test coverage

    # No tests — check message for test-related keywords
    test_keywords = ["test", "spec", "coverage", "unit", "integration"]
    msg_lower = message.lower()
    if any(k in msg_lower for k in test_keywords):
        return 35

    # No tests at all
    has_critical_files = any(is_critical_file(f) for f in non_test_files)
    return 75 if has_critical_files else 55


def calculate_bug_pattern_score(message: str, file_history: Dict[str, Any]) -> float:
    """Score based on bug-fix patterns and revert indicators."""
    score = 0

    # Check if this is a revert
    if message.lower().startswith("revert"):
        score += 30

    # Check historical bug fix ratio
    bug_fix_ratio = file_history.get("avg_bug_fix_ratio", 0)
    score += min(50, bug_fix_ratio * 100)

    # Large number of previous reverts
    revert_count = file_history.get("revert_count", 0)
    score += min(20, revert_count * 5)

    return min(100, score)


def calculate_static_analysis_score(smell_count: int, critical_smell_count: int) -> float:
    """Score based on static analysis findings."""
    if smell_count == 0:
        return 5

    base_score = min(60, smell_count * 8)
    critical_bonus = min(40, critical_smell_count * 15)
    return min(100, base_score + critical_bonus)


def calculate_merge_conflict_score(conflict_count: int, days: int = 30) -> float:
    """Score based on merge conflict history."""
    if conflict_count == 0:
        return 5
    # Normalize per 30 days
    normalized = conflict_count * (30 / max(days, 1))
    return min(100, normalized * 12)


def analyze_commit_risk(
    message: str,
    files: List[str],
    lines_added: int,
    lines_removed: int,
    files_changed: int,
    file_bug_fix_counts: Optional[Dict[str, int]] = None,
    file_commit_counts: Optional[Dict[str, int]] = None,
    smell_count: int = 0,
    critical_smell_count: int = 0,
    conflict_count: int = 0,
    file_history: Optional[Dict[str, Any]] = None,
) -> RiskAnalysisResult:
    """
    Main function: calculate commit risk score with explainable factors.
    Returns a RiskAnalysisResult with overall score, level, and factor breakdown.
    """
    file_bug_fix_counts = file_bug_fix_counts or {}
    file_commit_counts = file_commit_counts or {}
    file_history = file_history or {}

    # --- Calculate individual signal scores ---
    size_score = calculate_commit_size_score(lines_added, lines_removed, files_changed)
    criticality_score = calculate_file_criticality_score(files)
    historical_score = calculate_historical_instability_score(
        file_bug_fix_counts, file_commit_counts, files
    )
    test_score = calculate_test_coverage_score(files, message)
    bug_pattern_score = calculate_bug_pattern_score(message, file_history)
    static_score = calculate_static_analysis_score(smell_count, critical_smell_count)
    conflict_score = calculate_merge_conflict_score(conflict_count)

    # Complexity score is estimated from size + critical file ratio
    complexity_score = (size_score * 0.5 + criticality_score * 0.5)

    # --- Define weighted factors ---
    factors = [
        RiskFactor(
            name="Commit Size",
            description=f"Changed {lines_added + lines_removed} lines across {files_changed} files",
            score=size_score,
            weight=0.15,
        ),
        RiskFactor(
            name="File Criticality",
            description=_describe_file_criticality(files),
            score=criticality_score,
            weight=0.15,
        ),
        RiskFactor(
            name="Code Complexity",
            description="Estimated complexity based on change scope and file sensitivity",
            score=complexity_score,
            weight=0.15,
        ),
        RiskFactor(
            name="Historical Instability",
            description=_describe_historical_instability(file_bug_fix_counts, files),
            score=historical_score,
            weight=0.15,
        ),
        RiskFactor(
            name="Static Analysis",
            description=f"Detected {smell_count} code issues ({critical_smell_count} critical)",
            score=static_score,
            weight=0.15,
        ),
        RiskFactor(
            name="Test Coverage Signal",
            description=_describe_test_coverage(files, message),
            score=test_score,
            weight=0.10,
        ),
        RiskFactor(
            name="Bug/Revert Patterns",
            description=_describe_bug_patterns(message, file_history),
            score=bug_pattern_score,
            weight=0.10,
        ),
        RiskFactor(
            name="Merge Conflict History",
            description=f"Files involved in {conflict_count} merge conflicts",
            score=conflict_score,
            weight=0.05,
        ),
    ]

    # --- Compute overall score ---
    overall_score = sum(f.contribution for f in factors)
    overall_score = max(0, min(100, overall_score))

    risk_level = score_to_level(overall_score)

    # Confidence based on data availability
    data_completeness = (
        (1 if file_bug_fix_counts else 0) +
        (1 if smell_count > 0 else 0) +
        (1 if conflict_count > 0 else 0) +
        (1 if file_history else 0)
    ) / 4
    confidence = score_to_confidence(
        factors_count=sum(1 for f in factors if f.score > 10),
        data_completeness=data_completeness,
    )

    # --- Bug-inducing detection ---
    is_bug_inducing, bug_confidence = _detect_bug_inducing(
        overall_score, criticality_score, test_score, historical_score, message, files
    )

    # --- Build explanation ---
    explanation, summary_points = _build_explanation(
        overall_score, risk_level, factors, files, message, is_bug_inducing
    )

    return RiskAnalysisResult(
        overall_score=overall_score,
        risk_level=risk_level,
        confidence=confidence,
        factors=factors,
        explanation=explanation,
        is_bug_inducing=is_bug_inducing,
        bug_confidence=bug_confidence,
        summary_points=summary_points,
    )


def _describe_file_criticality(files: List[str]) -> str:
    critical = [f for f in files if is_critical_file(f)]
    if not critical:
        return "No critical system files detected"
    names = [f.split("/")[-1] for f in critical[:3]]
    return f"Modifies sensitive files: {', '.join(names)}"


def _describe_historical_instability(bug_fixes: Dict, files: List[str]) -> str:
    high_risk = [f for f in files if bug_fixes.get(f, 0) >= 2]
    if not high_risk:
        return "Files have stable change history"
    names = [f.split("/")[-1] for f in high_risk[:3]]
    return f"Files with frequent bug-fix history: {', '.join(names)}"


def _describe_test_coverage(files: List[str], message: str) -> str:
    if has_test_changes(files):
        return "Test changes detected — coverage signal is positive"
    non_test = [f for f in files if not is_test_file(f)]
    if non_test and any(is_critical_file(f) for f in non_test):
        return "No test changes detected for critical file modifications"
    return "No corresponding test changes detected"


def _describe_bug_patterns(message: str, file_history: Dict) -> str:
    parts = []
    if message.lower().startswith("revert"):
        parts.append("This is a revert commit")
    if is_bug_fix_message(message):
        parts.append("Commit message suggests a bug fix")
    ratio = file_history.get("avg_bug_fix_ratio", 0)
    if ratio > 0.3:
        parts.append("High historical bug-fix frequency in modified files")
    return "; ".join(parts) if parts else "No significant bug/revert patterns detected"


def _detect_bug_inducing(
    overall_score: float,
    criticality: float,
    test_score: float,
    historical: float,
    message: str,
    files: List[str],
) -> tuple[bool, str]:
    """Heuristically determine if this commit may be bug-inducing."""
    signals = 0

    if overall_score >= 65:
        signals += 2
    elif overall_score >= 45:
        signals += 1

    if criticality >= 70:
        signals += 2
    if test_score >= 65:
        signals += 1  # No tests = signal
    if historical >= 60:
        signals += 1
    if any(is_critical_file(f) for f in files):
        signals += 1

    # Revert commits are often triggered by bug-inducing previous commits
    msg_lower = message.lower()
    if "revert" in msg_lower:
        signals -= 1  # Reverts fix bugs, not introduce them
    if is_bug_fix_message(message):
        signals -= 1

    is_bug_inducing = signals >= 3

    if signals >= 5:
        confidence = "high"
    elif signals >= 3:
        confidence = "medium"
    else:
        confidence = "low"

    return is_bug_inducing, confidence


def _build_explanation(
    score: float,
    level: str,
    factors: List[RiskFactor],
    files: List[str],
    message: str,
    is_bug_inducing: bool,
) -> tuple[str, List[str]]:
    """Build a human-readable explanation of the risk score."""
    level_names = {
        "very_low": "Very Low",
        "low": "Low",
        "medium": "Medium",
        "high": "High",
        "critical": "Critical",
    }
    level_name = level_names.get(level, level)

    # Sort factors by contribution descending
    top_factors = sorted(factors, key=lambda f: f.contribution, reverse=True)[:4]

    summary_points = []
    for f in top_factors:
        if f.score > 30:
            summary_points.append(f.description)

    if is_bug_inducing:
        summary_points.append(
            "This commit exhibits patterns that are potentially bug-inducing (confidence varies by data)"
        )

    explanation = (
        f"Risk score: {score:.0f}/100 — {level_name}. "
        f"This AI-assisted estimate is based on {len(factors)} weighted signals including "
        f"commit size, file criticality, historical instability, and test coverage. "
        f"Primary contributors: {'; '.join(f.name for f in top_factors[:2])}. "
        f"Note: this is an engineering risk estimate, not a definitive bug prediction."
    )

    return explanation, summary_points
