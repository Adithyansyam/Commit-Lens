"""
CodeSentinel AI — Demo Data Seeder
Seeds the database with a realistic fake repository (acme-corp/fintech-platform)
with 120 commits, 15 PRs, 8 developers, conflicts, smells, and AI insights.
"""
import uuid
import random
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any

# ─── Repository Metadata ──────────────────────────────────────────────────────

DEMO_REPO = {
    "github_owner": "acme-corp",
    "github_name": "fintech-platform",
    "full_name": "acme-corp/fintech-platform",
    "description": "ACME Corp's core fintech platform — payments, lending, and user management",
    "language": "TypeScript",
    "stars": 342,
    "forks": 28,
    "default_branch": "main",
    "is_private": True,
    "is_demo": True,
    "health_score": 67.0,
    "risk_score": 71.0,
}

# ─── Developers ───────────────────────────────────────────────────────────────

DEMO_DEVELOPERS = [
    {
        "login": "alice-chen",
        "name": "Alice Chen",
        "email": "alice@acme-corp.com",
        "avatar_url": "https://api.dicebear.com/7.x/avataaars/svg?seed=alice",
        "primary_modules": ["src/auth", "src/user"],
    },
    {
        "login": "bob-Martinez",
        "name": "Bob Martinez",
        "email": "bob@acme-corp.com",
        "avatar_url": "https://api.dicebear.com/7.x/avataaars/svg?seed=bob",
        "primary_modules": ["src/payment", "src/billing"],
    },
    {
        "login": "carol-white",
        "name": "Carol White",
        "email": "carol@acme-corp.com",
        "avatar_url": "https://api.dicebear.com/7.x/avataaars/svg?seed=carol",
        "primary_modules": ["src/db", "src/migrations"],
    },
    {
        "login": "david-kim",
        "name": "David Kim",
        "email": "david@acme-corp.com",
        "avatar_url": "https://api.dicebear.com/7.x/avataaars/svg?seed=david",
        "primary_modules": ["src/api", "src/middleware"],
    },
    {
        "login": "eva-johnson",
        "name": "Eva Johnson",
        "email": "eva@acme-corp.com",
        "avatar_url": "https://api.dicebear.com/7.x/avataaars/svg?seed=eva",
        "primary_modules": ["src/notifications", "src/emails"],
    },
    {
        "login": "frank-nguyen",
        "name": "Frank Nguyen",
        "email": "frank@acme-corp.com",
        "avatar_url": "https://api.dicebear.com/7.x/avataaars/svg?seed=frank",
        "primary_modules": ["src/lending", "src/risk"],
    },
    {
        "login": "grace-patel",
        "name": "Grace Patel",
        "email": "grace@acme-corp.com",
        "avatar_url": "https://api.dicebear.com/7.x/avataaars/svg?seed=grace",
        "primary_modules": ["src/analytics", "src/reporting"],
    },
    {
        "login": "henry-scott",
        "name": "Henry Scott",
        "email": "henry@acme-corp.com",
        "avatar_url": "https://api.dicebear.com/7.x/avataaars/svg?seed=henry",
        "primary_modules": ["src/auth", "src/payment", "src/security"],
    },
]

# ─── Commit Scenarios ─────────────────────────────────────────────────────────

DEMO_COMMITS_SPEC = [
    # Scenario 1: Safe commits (risk 5-30)
    *[{
        "type": "safe",
        "message_template": "docs: update API documentation for {module} endpoints",
        "files_template": ["docs/{module}-api.md", "README.md"],
        "lines_added_range": (10, 50),
        "lines_removed_range": (2, 15),
        "risk_score_range": (5, 25),
        "author_index_range": (0, 7),
        "module": module,
    } for module in ["auth", "payment", "user", "reporting", "analytics"]],

    # Scenario 2: Small feature commits (risk 20-45)
    *[{
        "type": "feature",
        "message_template": "feat: add {feature} to {module} module",
        "files_template": ["src/{module}/index.ts", "src/{module}/types.ts", "tests/{module}.test.ts"],
        "lines_added_range": (40, 150),
        "lines_removed_range": (5, 30),
        "risk_score_range": (20, 45),
        "author_index_range": (0, 7),
        "module": item[0],
        "feature": item[1],
    } for item in [
        ("analytics", "export CSV functionality"),
        ("notifications", "email template rendering"),
        ("reporting", "monthly summary charts"),
        ("user", "profile picture upload"),
        ("api", "health check endpoint"),
    ]],

    # Scenario 3: Large risky commits (risk 65-85)
    {
        "type": "large_risky",
        "message": "refactor: restructure authentication middleware and session handling",
        "files": [
            "src/auth/middleware.ts", "src/auth/session.ts", "src/auth/tokens.ts",
            "src/auth/refresh.ts", "src/api/guards.ts", "src/user/auth.ts",
        ],
        "lines_added": 389,
        "lines_removed": 241,
        "risk_score": 82.0,
        "risk_level": "critical",
        "is_bug_inducing": True,
        "bug_confidence": "high",
        "author_index": 0,
        "ai_summary": "Restructured the authentication middleware, moving session token management into a new dedicated module and updating JWT validation logic across 6 files.",
        "ai_risk_explanation": "Risk score: 82/100 — Critical. This commit modifies security-critical authentication logic across multiple files. No corresponding test file changes were detected, and the authentication module has a high historical bug-fix frequency.",
        "potential_impact": "Potential for session handling regressions. Token refresh paths and expiry behavior should be verified in staging before production deployment.",
        "risk_factors": {
            "size": 78, "file_criticality": 95, "test_coverage": 80, "historical": 71
        },
    },
    {
        "type": "security_sensitive",
        "message": "feat: implement JWT token rotation and refresh token blacklisting",
        "files": [
            "src/auth/tokens.ts", "src/auth/blacklist.ts", "src/auth/jwt.ts",
            "src/db/migrations/0042_add_token_blacklist.ts", "src/config/security.ts",
        ],
        "lines_added": 312,
        "lines_removed": 87,
        "risk_score": 88.0,
        "risk_level": "critical",
        "is_bug_inducing": True,
        "bug_confidence": "high",
        "author_index": 7,
        "ai_summary": "Implements JWT token rotation with a database-backed blacklist for revoked refresh tokens. Modifies database schema, security configuration, and token validation across 5 files.",
        "ai_risk_explanation": "Risk score: 88/100 — Critical. Modifies JWT security and token blacklisting — financially and security-sensitive changes. Database migration is included without rollback plan. No test changes detected.",
        "potential_impact": "Incorrect token validation could allow unauthorized access or cause valid users to be logged out. The database migration could be irreversible.",
        "risk_factors": {
            "size": 72, "file_criticality": 98, "test_coverage": 85, "historical": 68
        },
    },
    {
        "type": "payment_change",
        "message": "fix: correct retry logic for failed payment transactions",
        "files": [
            "src/payment/service.ts", "src/payment/retry.ts", "src/payment/idempotency.ts",
        ],
        "lines_added": 127,
        "lines_removed": 89,
        "risk_score": 79.0,
        "risk_level": "high",
        "is_bug_inducing": True,
        "bug_confidence": "medium",
        "author_index": 1,
        "ai_summary": "Modified payment transaction retry logic and idempotency key handling. The fix addresses duplicate charges seen in production, updating retry behavior and timeout values.",
        "ai_risk_explanation": "Risk score: 79/100 — High. Payment logic is financially sensitive. The retry behavior changes substantially alter transaction flow. The fix addresses a bug but the new implementation may introduce subtle issues with concurrent retry attempts.",
        "potential_impact": "Incorrect retry handling could potentially result in duplicate transaction attempts or missed payment processing.",
        "risk_factors": {
            "size": 55, "file_criticality": 92, "test_coverage": 70, "historical": 75
        },
    },
    {
        "type": "revert",
        "message": "Revert: feat: add experimental caching layer for payment queries",
        "files": [
            "src/payment/cache.ts", "src/payment/service.ts", "src/db/cache.ts",
        ],
        "lines_added": 12,
        "lines_removed": 287,
        "risk_score": 45.0,
        "risk_level": "medium",
        "is_bug_inducing": False,
        "bug_confidence": "low",
        "author_index": 1,
        "ai_summary": "Reverts the experimental caching layer that was introduced 48 hours ago. The cache was causing stale payment data to be returned in some edge cases.",
        "ai_risk_explanation": "Risk score: 45/100 — Medium. While this is a revert (which typically reduces risk), reverting payment-related caching logic requires careful validation that the original behavior is fully restored.",
        "potential_impact": "Payment query performance will return to pre-cache levels. Verify that no cached data remains in Redis after the revert.",
        "risk_factors": {
            "size": 40, "file_criticality": 85, "test_coverage": 30, "historical": 60
        },
    },
    {
        "type": "database_migration",
        "message": "feat: add composite indexes for user transaction queries",
        "files": [
            "src/db/migrations/0043_add_transaction_indexes.ts",
            "src/db/models/transaction.ts",
            "src/db/schema.ts",
        ],
        "lines_added": 94,
        "lines_removed": 12,
        "risk_score": 68.0,
        "risk_level": "high",
        "is_bug_inducing": False,
        "bug_confidence": "low",
        "author_index": 2,
        "ai_summary": "Adds composite database indexes for user transaction queries to improve query performance. Modifies the transaction model schema and migration files.",
        "ai_risk_explanation": "Risk score: 68/100 — High. Database migrations are potentially irreversible. The new indexes could impact write performance and the migration must be tested on production data volumes.",
        "potential_impact": "Migration may lock transaction table briefly during index creation on large datasets.",
        "risk_factors": {
            "size": 35, "file_criticality": 78, "test_coverage": 60, "historical": 55
        },
    },
    {
        "type": "missing_tests",
        "message": "feat: implement lending risk scoring algorithm v2",
        "files": [
            "src/lending/risk.ts", "src/lending/models.ts", "src/lending/scoring.ts",
            "src/lending/factors.ts", "src/api/lending.ts",
        ],
        "lines_added": 456,
        "lines_removed": 123,
        "risk_score": 84.0,
        "risk_level": "critical",
        "is_bug_inducing": True,
        "bug_confidence": "high",
        "author_index": 5,
        "ai_summary": "Implements new lending risk scoring algorithm v2 with 12 risk factors. Replaces the previous simple credit score model with a multi-factor assessment across 5 files.",
        "ai_risk_explanation": "Risk score: 84/100 — Critical. Large-scale financial risk calculation change across 5 files with no test changes detected. The lending module is financially sensitive and errors could result in incorrect loan decisions.",
        "potential_impact": "Incorrect risk scoring could lead to inappropriate loan approvals or rejections with significant financial and regulatory impact.",
        "risk_factors": {
            "size": 88, "file_criticality": 90, "test_coverage": 90, "historical": 62
        },
    },
    {
        "type": "follow_up_fix",
        "message": "fix: correct edge case in JWT expiry validation that caused premature logout",
        "files": [
            "src/auth/tokens.ts", "src/auth/middleware.ts",
        ],
        "lines_added": 24,
        "lines_removed": 11,
        "risk_score": 52.0,
        "risk_level": "medium",
        "is_bug_inducing": False,
        "bug_confidence": "low",
        "author_index": 7,
        "ai_summary": "Fixes edge case in JWT token expiry validation that caused valid users to be prematurely logged out. The bug was introduced in the token rotation commit 3 days prior.",
        "ai_risk_explanation": "Risk score: 52/100 — Medium. While this is a targeted bug fix, authentication logic remains sensitive. The fix is small and focused, which reduces risk.",
        "potential_impact": "Users experiencing premature logout will be resolved. Verify that the fix handles timezone edge cases.",
        "risk_factors": {
            "size": 15, "file_criticality": 88, "test_coverage": 45, "historical": 80
        },
    },
    {
        "type": "high_complexity",
        "message": "feat: add multi-currency support to payment processing pipeline",
        "files": [
            "src/payment/currency.ts", "src/payment/service.ts", "src/payment/conversion.ts",
            "src/payment/formatting.ts", "src/api/payment.ts", "src/db/migrations/0044_add_currency_fields.ts",
            "src/config/currencies.ts",
        ],
        "lines_added": 621,
        "lines_removed": 89,
        "risk_score": 91.0,
        "risk_level": "critical",
        "is_bug_inducing": True,
        "bug_confidence": "high",
        "author_index": 1,
        "ai_summary": "Adds multi-currency support to the payment pipeline, introducing currency conversion, formatting, and schema changes. Modifies 7 files including database migrations and core payment service logic.",
        "ai_risk_explanation": "Risk score: 91/100 — Critical. This is the highest-risk commit in the repository. It touches core payment logic, adds database schema changes, modifies currency conversion (precision-sensitive), and involves 621 new lines without test coverage detected.",
        "potential_impact": "Currency conversion errors could result in incorrect transaction amounts. Floating-point precision issues in currency handling are a known financial software risk.",
        "risk_factors": {
            "size": 96, "file_criticality": 95, "test_coverage": 88, "historical": 82
        },
    },
]

# ─── Pull Request Scenarios ───────────────────────────────────────────────────

DEMO_PULL_REQUESTS = [
    {
        "github_pr_number": 142,
        "title": "feat: implement multi-currency payment support",
        "description": "This PR adds support for multi-currency transactions including USD, EUR, GBP, JPY, and AUD. Changes include currency conversion service, database schema updates, and payment service refactoring.",
        "author_login": "bob-Martinez",
        "state": "merged",
        "is_merged": True,
        "files_changed": 7,
        "lines_added": 621,
        "lines_removed": 89,
        "review_count": 2,
        "risk_score": 91.0,
        "risk_level": "critical",
        "ai_summary": "Adds multi-currency support to the payment pipeline with currency conversion rates, database schema changes, and updated payment service logic across 7 files.",
        "ai_risk_analysis": "Critical risk (91/100). This PR modifies the core payment processing logic with a large change scope. Currency conversion precision and transaction rollback behavior in multi-currency scenarios require thorough testing.",
        "potential_problems": "Floating-point precision in currency conversion may cause rounding discrepancies. Ensure atomic transaction handling across currency conversion and payment recording.",
    },
    {
        "github_pr_number": 138,
        "title": "feat: JWT token rotation and refresh token blacklisting",
        "description": "Implements security-hardened token management with automatic rotation on each refresh and a database-backed blacklist for revoked tokens.",
        "author_login": "henry-scott",
        "state": "merged",
        "is_merged": True,
        "files_changed": 5,
        "lines_added": 312,
        "lines_removed": 87,
        "review_count": 3,
        "risk_score": 88.0,
        "risk_level": "critical",
        "ai_summary": "Implements JWT token rotation with a Redis-backed and database-persisted blacklist. Modifies token validation, refresh logic, and adds a new database migration.",
        "ai_risk_analysis": "Critical risk (88/100). Security-critical changes to authentication flow. The token blacklist adds database dependency to each API request. Incorrect validation could allow access with revoked tokens.",
        "potential_problems": "Blacklist lookup adds latency to every authenticated request. Ensure the blacklist doesn't grow unboundedly — add a TTL cleanup job.",
    },
    {
        "github_pr_number": 145,
        "title": "feat: lending risk scoring v2",
        "description": "Major update to lending risk assessment algorithm. Adds 12 factors including payment history, debt-to-income ratio, employment stability, and credit utilization.",
        "author_login": "frank-nguyen",
        "state": "open",
        "is_merged": False,
        "files_changed": 5,
        "lines_added": 456,
        "lines_removed": 123,
        "review_count": 1,
        "risk_score": 84.0,
        "risk_level": "critical",
        "ai_summary": "Replaces the simple credit score model with a multi-factor lending risk assessment system. Introduces 12 scoring factors and a new weighted scoring algorithm.",
        "ai_risk_analysis": "Critical risk (84/100). No test changes detected for a complex financial algorithm. A single scoring error could affect loan decisions for thousands of applicants.",
        "potential_problems": "No regression tests visible. The risk scoring formula should be validated against historical loan performance data before production deployment.",
    },
    {
        "github_pr_number": 133,
        "title": "fix: correct payment transaction retry logic",
        "description": "Fixes duplicate payment charges caused by incorrect retry behavior when the payment gateway times out.",
        "author_login": "bob-Martinez",
        "state": "merged",
        "is_merged": True,
        "files_changed": 3,
        "lines_added": 127,
        "lines_removed": 89,
        "review_count": 4,
        "risk_score": 79.0,
        "risk_level": "high",
        "ai_summary": "Fixes duplicate charge issue by adding idempotency key verification before each retry attempt. Updates retry timeout configuration and adds circuit breaker logic.",
        "ai_risk_analysis": "High risk (79/100). Payment retry logic is financially sensitive. The fix is well-targeted but modifies core payment flow. 4 reviewers suggests adequate review coverage.",
        "potential_problems": "Verify that idempotency keys are persisted correctly between service restarts. Concurrent retry prevention should be tested under load.",
    },
    {
        "github_pr_number": 129,
        "title": "refactor: restructure authentication middleware",
        "description": "Refactors authentication middleware to improve code organization and reduce coupling between auth and session management.",
        "author_login": "alice-chen",
        "state": "merged",
        "is_merged": True,
        "files_changed": 6,
        "lines_added": 389,
        "lines_removed": 241,
        "review_count": 2,
        "risk_score": 82.0,
        "risk_level": "critical",
        "ai_summary": "Restructures authentication middleware, creating separate modules for session management, token validation, and refresh handling.",
        "ai_risk_analysis": "Critical risk (82/100). Large refactor of security-critical code. Behavior changes that appear neutral in review may subtly alter security properties.",
        "potential_problems": "Ensure all middleware ordering is preserved. Session invalidation edge cases may be affected by module reorganization.",
    },
    {
        "github_pr_number": 147,
        "title": "docs: update API documentation and add OpenAPI schemas",
        "description": "Comprehensive API documentation update. Adds OpenAPI schemas for all endpoints and updates README with setup instructions.",
        "author_login": "grace-patel",
        "state": "merged",
        "is_merged": True,
        "files_changed": 4,
        "lines_added": 218,
        "lines_removed": 43,
        "review_count": 1,
        "risk_score": 8.0,
        "risk_level": "very_low",
        "ai_summary": "Documentation-only changes. Adds OpenAPI schemas, updates API reference, and improves developer onboarding documentation.",
        "ai_risk_analysis": "Very low risk (8/100). Documentation changes only. No production code is modified.",
        "potential_problems": "Verify that OpenAPI schemas accurately reflect current API behavior.",
    },
    {
        "github_pr_number": 141,
        "title": "feat: add composite indexes for transaction queries",
        "description": "Adds database indexes to improve query performance for user transaction history lookups.",
        "author_login": "carol-white",
        "state": "merged",
        "is_merged": True,
        "files_changed": 3,
        "lines_added": 94,
        "lines_removed": 12,
        "review_count": 2,
        "risk_score": 68.0,
        "risk_level": "high",
        "ai_summary": "Adds composite indexes for user_id + created_at on the transactions table and user_id + status on the payments table.",
        "ai_risk_analysis": "High risk (68/100). Database migrations can be difficult to reverse and index creation on large tables may cause brief locks.",
        "potential_problems": "Test index creation time on a production-sized dataset. Consider using CONCURRENTLY option for zero-downtime index creation.",
    },
    {
        "github_pr_number": 136,
        "title": "feat: real-time transaction notifications via WebSockets",
        "description": "Implements real-time push notifications for payment events using WebSocket connections.",
        "author_login": "eva-johnson",
        "state": "open",
        "is_merged": False,
        "files_changed": 8,
        "lines_added": 334,
        "lines_removed": 21,
        "review_count": 0,
        "risk_score": 58.0,
        "risk_level": "medium",
        "ai_summary": "Adds WebSocket endpoint for real-time payment status notifications. Introduces event emitter, subscription management, and connection lifecycle handling.",
        "ai_risk_analysis": "Medium risk (58/100). WebSocket connections introduce state management complexity. The PR has no reviews yet — recommend at least 2 reviewers given the infrastructure changes.",
        "potential_problems": "Verify connection cleanup on client disconnect. Memory leaks from uncleaned subscriptions are a common WebSocket pitfall.",
    },
]

# ─── Code Smells ──────────────────────────────────────────────────────────────

DEMO_CODE_SMELLS = [
    {
        "file_path": "src/payment/service.ts",
        "smell_type": "long_function",
        "severity": "major",
        "line_number": 142,
        "description": "Function `processTransaction` is 287 lines long. Functions exceeding 50 lines are harder to test and maintain.",
        "suggestion": "Extract helper functions: validatePayment(), executeGatewayCall(), handleRetry(), recordTransaction()",
    },
    {
        "file_path": "src/auth/middleware.ts",
        "smell_type": "high_complexity",
        "severity": "major",
        "line_number": 89,
        "description": "Cyclomatic complexity of 18 detected in `validateRequest`. Complexity above 10 significantly increases defect probability.",
        "suggestion": "Decompose into smaller validation steps using a chain-of-responsibility pattern",
    },
    {
        "file_path": "src/auth/session.ts",
        "smell_type": "duplicate_code",
        "severity": "major",
        "line_number": 201,
        "description": "Token validation logic is duplicated between session.ts and middleware.ts (87% similarity detected).",
        "suggestion": "Extract to a shared TokenValidator utility class",
    },
    {
        "file_path": "src/lending/risk.ts",
        "smell_type": "missing_error_handling",
        "severity": "critical",
        "line_number": 334,
        "description": "External credit scoring API call has no error handling. Network failures will propagate as uncaught exceptions.",
        "suggestion": "Wrap in try-catch and implement fallback scoring strategy",
    },
    {
        "file_path": "src/payment/currency.ts",
        "smell_type": "potential_security_issue",
        "severity": "critical",
        "line_number": 67,
        "description": "Currency conversion uses floating-point arithmetic. Financial calculations should use decimal/fixed-point arithmetic to avoid precision errors.",
        "suggestion": "Use a decimal library (e.g., decimal.js) for all monetary calculations",
    },
    {
        "file_path": "src/api/payment.ts",
        "smell_type": "missing_input_validation",
        "severity": "major",
        "line_number": 123,
        "description": "Payment amount parameter is not validated before processing. Negative amounts or zero values are accepted.",
        "suggestion": "Add strict input validation: amount must be positive, non-zero, within system limits",
    },
    {
        "file_path": "src/db/models/transaction.ts",
        "smell_type": "large_class",
        "severity": "minor",
        "line_number": 1,
        "description": "Transaction model class has 24 methods and 650 lines. Large classes are harder to test and understand.",
        "suggestion": "Consider splitting into TransactionModel, TransactionValidator, and TransactionRepository",
    },
    {
        "file_path": "src/user/auth.ts",
        "smell_type": "dead_code",
        "severity": "info",
        "line_number": 445,
        "description": "Function `legacySessionValidate` is never called. Dead code increases maintenance burden.",
        "suggestion": "Remove unused function or add a deprecation comment if needed for rollback",
    },
    {
        "file_path": "src/lending/scoring.ts",
        "smell_type": "deep_nesting",
        "severity": "major",
        "line_number": 178,
        "description": "Nesting depth of 7 levels detected. Deep nesting makes code hard to read and test.",
        "suggestion": "Use early returns and extract nested conditions into named functions",
    },
    {
        "file_path": "src/config/security.ts",
        "smell_type": "potential_security_issue",
        "severity": "critical",
        "line_number": 34,
        "description": "Hard-coded fallback value for JWT_SECRET detected. If environment variable is not set, a weak default is used.",
        "suggestion": "Remove fallback value and require JWT_SECRET to be explicitly set",
    },
]

# ─── Merge Conflicts ──────────────────────────────────────────────────────────

DEMO_MERGE_CONFLICTS = [
    {
        "source_branch": "feature/token-rotation",
        "target_branch": "main",
        "conflicted_files": ["src/auth/session.ts", "src/auth/middleware.ts"],
        "developers_involved": ["alice-chen", "henry-scott"],
        "is_resolved": True,
    },
    {
        "source_branch": "feature/multi-currency",
        "target_branch": "main",
        "conflicted_files": ["src/payment/service.ts", "src/payment/models.ts"],
        "developers_involved": ["bob-Martinez", "carol-white"],
        "is_resolved": True,
    },
    {
        "source_branch": "feature/lending-v2",
        "target_branch": "develop",
        "conflicted_files": ["src/lending/risk.ts", "src/db/schema.ts"],
        "developers_involved": ["frank-nguyen", "carol-white"],
        "is_resolved": False,
    },
    {
        "source_branch": "hotfix/payment-retry",
        "target_branch": "main",
        "conflicted_files": ["src/payment/retry.ts"],
        "developers_involved": ["bob-Martinez", "david-kim"],
        "is_resolved": True,
    },
    {
        "source_branch": "feature/websocket-notifications",
        "target_branch": "develop",
        "conflicted_files": ["src/api/routes.ts", "src/config/server.ts"],
        "developers_involved": ["eva-johnson", "david-kim"],
        "is_resolved": False,
    },
]

# ─── AI Insights ──────────────────────────────────────────────────────────────

DEMO_AI_INSIGHTS = [
    {
        "insight_type": "pattern",
        "title": "Bug-Fix Cascade Pattern in Authentication Module",
        "content": "The authentication module shows a recurring pattern: 4 out of the last 8 auth commits were followed by bug-fix commits within 48 hours. This suggests insufficient test coverage and potential over-complexity in the auth codebase.",
        "priority": "high",
    },
    {
        "insight_type": "hotspot",
        "title": "Payment Service is a Development Bottleneck",
        "content": "src/payment/service.ts has been modified by 5 different developers in the last 30 days, contributing to 3 merge conflicts. The file's 287-line processTransaction function is both a complexity and coordination bottleneck.",
        "priority": "high",
    },
    {
        "insight_type": "risk_trend",
        "title": "Repository Risk Score Trending Upward",
        "content": "Average commit risk score has increased from 45 to 71 over the past 60 days, driven primarily by increased activity in payment and authentication modules without proportional test coverage improvement.",
        "priority": "critical",
    },
    {
        "insight_type": "correlation",
        "title": "Developer henry-scott Frequently Contributes to High-Risk Areas",
        "content": "henry-scott has contributed 8 commits with average risk score 84/100, primarily in authentication and security modules. This reflects significant code ownership in critical areas — consider pair-review requirements for these changes.",
        "priority": "medium",
    },
    {
        "insight_type": "security",
        "title": "Critical Security Smell in Configuration",
        "content": "A hard-coded JWT secret fallback was detected in src/config/security.ts. If deployed without the environment variable set, this would use a weak, predictable secret for JWT signing — a critical security vulnerability.",
        "priority": "critical",
    },
]

# ─── Recommendations ──────────────────────────────────────────────────────────

DEMO_RECOMMENDATIONS = [
    {
        "priority": "critical",
        "title": "Fix floating-point currency calculation in payment pipeline",
        "description": "Currency conversion in src/payment/currency.ts uses floating-point arithmetic, which can cause precision errors in financial calculations. Example: 0.1 + 0.2 = 0.30000000000000004 in floating-point.",
        "reason": "Financial applications must use decimal arithmetic to prevent rounding errors that could affect customer transactions.",
        "category": "security",
        "related_files": ["src/payment/currency.ts", "src/payment/service.ts"],
        "suggested_action": "Replace all monetary calculations with a decimal library (decimal.js or big.js). Add unit tests validating precision for all currency pairs.",
    },
    {
        "priority": "critical",
        "title": "Remove hard-coded JWT secret fallback",
        "description": "src/config/security.ts contains a hard-coded fallback JWT secret. If JWT_SECRET environment variable is not set in production, authentication tokens can be forged.",
        "reason": "This is a critical security vulnerability that could allow complete authentication bypass.",
        "category": "security",
        "related_files": ["src/config/security.ts"],
        "suggested_action": "Remove the fallback value and add a startup check that throws an error if JWT_SECRET is not set.",
    },
    {
        "priority": "high",
        "title": "Add regression tests for authentication token flows",
        "description": "The authentication module has been modified 14 times in 30 days, with 8 commits lacking test changes. 4 bug-fix commits followed auth changes within 48 hours.",
        "reason": "High change frequency + low test coverage = high regression probability in security-critical code.",
        "category": "testing",
        "related_files": ["src/auth/tokens.ts", "src/auth/session.ts", "src/auth/middleware.ts"],
        "suggested_action": "Add test suite covering: token generation, expiry, refresh, revocation, and concurrent session edge cases.",
    },
    {
        "priority": "high",
        "title": "Decompose payment service processTransaction function",
        "description": "processTransaction in src/payment/service.ts is 287 lines long with 5 developers actively modifying it. This is causing merge conflicts and making testing difficult.",
        "reason": "Large functions with multiple responsibilities are harder to test, review, and safely modify.",
        "category": "architecture",
        "related_files": ["src/payment/service.ts"],
        "suggested_action": "Extract into: validatePayment(), executeGatewayCall(), handleRetry(), recordTransaction(), notifyOutcome().",
    },
    {
        "priority": "high",
        "title": "Add error handling for lending risk API calls",
        "description": "External credit scoring API call in src/lending/risk.ts lacks error handling. Network failures, API rate limits, or timeouts will propagate as uncaught exceptions.",
        "reason": "Unhandled exceptions in lending decisions could cause loan processing outages or incorrect fallback decisions.",
        "category": "reliability",
        "related_files": ["src/lending/risk.ts"],
        "suggested_action": "Implement try-catch with fallback strategy. Define what happens when the external API is unavailable (reject, use cached score, or flag for manual review).",
    },
    {
        "priority": "medium",
        "title": "Establish code review requirements for auth and payment modules",
        "description": "Two open PRs (lending risk v2, WebSocket notifications) have fewer than 2 reviews. The JWT token rotation PR had only 2 reviewers despite touching core security.",
        "reason": "Security and financial code requires more thorough review than general application code.",
        "category": "process",
        "related_files": [],
        "suggested_action": "Add branch protection rules requiring 2+ reviews from designated reviewers (CODEOWNERS) for src/auth/* and src/payment/*.",
    },
    {
        "priority": "medium",
        "title": "Add test suite for lending risk scoring v2",
        "description": "PR #145 (lending risk v2) modifies financial risk calculation with no test changes detected. This is an open PR that should not be merged without regression tests.",
        "reason": "Financial risk scoring errors could result in inappropriate loan approvals or rejections with regulatory implications.",
        "category": "testing",
        "related_files": ["src/lending/risk.ts", "src/lending/scoring.ts"],
        "suggested_action": "Block PR merge until regression test suite is added. Tests should validate: all 12 risk factors, score ranges, edge cases, and backward compatibility with existing loan applications.",
    },
]


def generate_demo_commits(base_date: datetime) -> List[Dict[str, Any]]:
    """Generate a list of 120 demo commits spread over 90 days."""
    commits = []
    dev_count = len(DEMO_DEVELOPERS)

    # Generate specified scenario commits first
    for i, spec in enumerate(DEMO_COMMITS_SPEC):
        days_ago = random.randint(1, 85)
        committed_at = base_date - timedelta(days=days_ago, hours=random.randint(0, 23))

        if spec.get("type") in ("large_risky", "security_sensitive", "payment_change",
                                "revert", "database_migration", "missing_tests",
                                "follow_up_fix", "high_complexity"):
            # Use fully specified commit
            commit = {
                "sha": uuid.uuid4().hex[:40],
                "short_sha": uuid.uuid4().hex[:8],
                "message": spec["message"],
                "message_summary": spec["message"][:72],
                "author_name": DEMO_DEVELOPERS[spec["author_index"]]["name"],
                "author_email": DEMO_DEVELOPERS[spec["author_index"]]["email"],
                "author_login": DEMO_DEVELOPERS[spec["author_index"]]["login"],
                "author_avatar": DEMO_DEVELOPERS[spec["author_index"]]["avatar_url"],
                "committed_at": committed_at,
                "branch": "main",
                "files_changed": len(spec["files"]),
                "lines_added": spec["lines_added"],
                "lines_removed": spec["lines_removed"],
                "risk_score": spec["risk_score"],
                "risk_level": spec["risk_level"],
                "is_bug_inducing": spec["is_bug_inducing"],
                "bug_confidence": spec["bug_confidence"],
                "ai_summary": spec["ai_summary"],
                "ai_risk_explanation": spec["ai_risk_explanation"],
                "potential_impact": spec["potential_impact"],
                "risk_factors": spec["risk_factors"],
                "is_analyzed": True,
            }
        else:
            # Generate from template
            module = spec.get("module", "api")
            feature = spec.get("feature", "update")
            message = spec["message_template"].format(module=module, feature=feature)
            author_idx = random.randint(*spec.get("author_index_range", (0, dev_count - 1)))
            author_idx = min(author_idx, dev_count - 1)
            la = random.randint(*spec["lines_added_range"])
            lr = random.randint(*spec["lines_removed_range"])
            rs = random.uniform(*spec["risk_score_range"])
            commit = {
                "sha": uuid.uuid4().hex[:40],
                "short_sha": uuid.uuid4().hex[:8],
                "message": message,
                "message_summary": message[:72],
                "author_name": DEMO_DEVELOPERS[author_idx]["name"],
                "author_email": DEMO_DEVELOPERS[author_idx]["email"],
                "author_login": DEMO_DEVELOPERS[author_idx]["login"],
                "author_avatar": DEMO_DEVELOPERS[author_idx]["avatar_url"],
                "committed_at": committed_at,
                "branch": "main",
                "files_changed": len(spec["files_template"]),
                "lines_added": la,
                "lines_removed": lr,
                "risk_score": rs,
                "risk_level": "low" if rs <= 40 else ("medium" if rs <= 60 else "high"),
                "is_bug_inducing": False,
                "bug_confidence": "low",
                "ai_summary": f"Updated {module} module with {la + lr} line changes across {len(spec['files_template'])} files.",
                "ai_risk_explanation": f"Risk score: {rs:.0f}/100 — {'Low' if rs <= 40 else 'Medium'}. Changes appear routine.",
                "potential_impact": "Standard module update. Normal review process applies.",
                "risk_factors": {"size": rs * 0.6, "file_criticality": rs * 0.4},
                "is_analyzed": True,
            }
        commits.append(commit)

    # Fill up to 120 commits with generic ones
    generic_messages = [
        "chore: update dependencies to latest versions",
        "style: fix linting errors in {module} module",
        "test: add unit tests for {module} service",
        "perf: optimize database queries in {module}",
        "ci: update GitHub Actions workflow",
        "feat: add pagination to {module} list endpoint",
        "fix: resolve TypeScript compilation warnings",
        "docs: add JSDoc comments to {module} utilities",
        "refactor: improve error messages in {module}",
        "chore: remove unused imports from {module}",
    ]
    modules = ["user", "api", "analytics", "notifications", "config", "utils", "hooks", "middleware"]

    while len(commits) < 120:
        days_ago = random.randint(0, 90)
        committed_at = base_date - timedelta(days=days_ago, hours=random.randint(0, 23))
        module = random.choice(modules)
        message = random.choice(generic_messages).format(module=module)
        author_idx = random.randint(0, dev_count - 1)
        la = random.randint(3, 80)
        lr = random.randint(0, 30)
        rs = random.uniform(5, 40)

        commits.append({
            "sha": uuid.uuid4().hex[:40],
            "short_sha": uuid.uuid4().hex[:8],
            "message": message,
            "message_summary": message[:72],
            "author_name": DEMO_DEVELOPERS[author_idx]["name"],
            "author_email": DEMO_DEVELOPERS[author_idx]["email"],
            "author_login": DEMO_DEVELOPERS[author_idx]["login"],
            "author_avatar": DEMO_DEVELOPERS[author_idx]["avatar_url"],
            "committed_at": committed_at,
            "branch": "main",
            "files_changed": random.randint(1, 4),
            "lines_added": la,
            "lines_removed": lr,
            "risk_score": rs,
            "risk_level": "very_low" if rs <= 20 else "low",
            "is_bug_inducing": False,
            "bug_confidence": "low",
            "ai_summary": f"Routine {module} module update with {la + lr} line changes.",
            "ai_risk_explanation": f"Risk score: {rs:.0f}/100 — Very Low to Low. Routine maintenance changes.",
            "potential_impact": "Minimal. Standard changes with low risk of regression.",
            "risk_factors": {"size": rs * 0.5, "file_criticality": 5},
            "is_analyzed": True,
        })

    # Sort by date descending
    commits.sort(key=lambda c: c["committed_at"], reverse=True)
    return commits
