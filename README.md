# 🔍 CommitLens

### AI-Powered GitHub Repository Risk Intelligence

**CommitLens** is an agentic AI SaaS platform that analyzes GitHub repositories, commits, pull requests, and code changes to identify potential software risks before they become production problems.

It combines repository history, static analysis, machine learning signals, and AI reasoning to help developers understand **what changed, why it may be risky, and what should be reviewed next.**

---

## 🚀 The Problem

Modern software projects can contain thousands of:

* Commits
* Pull Requests
* Developers
* Files
* Code changes
* Branches
* Merges

When a bug appears in production, developers often have to manually investigate hundreds of changes to determine:

> **"Which change actually caused this problem?"**

Traditional GitHub interfaces show what changed, but they don't provide enough intelligence about **which changes are risky and why**.

This results in:

* Longer debugging time
* Missed risky changes
* Difficult code reviews
* Hidden technical debt
* Repeated bugs
* Increasing code complexity

---

# 💡 Our Solution

**CommitLens acts as an AI engineering investigator for your GitHub repositories.**

Connect a repository and CommitLens analyzes its development history.

```text
GitHub Repository
       ↓
Repository Collector
       ↓
Commit Analysis
       ↓
Pull Request Analysis
       ↓
Code Change Analysis
       ↓
Static Analysis
       ↓
Historical Correlation
       ↓
AI Risk Analysis
       ↓
Recommendations
       ↓
Developer Dashboard
```

The platform identifies suspicious patterns and presents them through an easy-to-understand dashboard.

---

# 🤖 Agentic AI

CommitLens is designed around an **agentic AI architecture** rather than a simple chatbot.

Different agents perform different tasks.

### Repository Agent

Collects:

* Commits
* Branches
* Pull Requests
* Changed files
* Developers
* Reviews
* Merge information

### Commit Intelligence Agent

Analyzes:

* Commit size
* Files modified
* Code complexity
* Historical changes
* Author activity
* Related commits
* Test changes

### Pull Request Agent

Analyzes:

* PR size
* Review activity
* Changed modules
* Risky modifications
* Merge status
* Historical patterns

### Static Analysis Agent

Detects:

* Code smells
* Complexity
* Duplicate code
* Potential security problems
* Missing error handling
* Possible bugs

### Historical Correlation Agent

Connects current changes with historical repository behavior.

For example:

```text
Commit A
   ↓
Authentication changed
   ↓
Commit B
   ↓
Authentication changed again
   ↓
Bug Fix
   ↓
Authentication bug fixed
```

CommitLens can recognize this historical pattern and increase the risk signal for similar future changes.

### Risk Analysis Agent

Combines all available signals and generates an explainable risk score.

### Recommendation Agent

Provides actionable recommendations to developers.

---

# 📊 Risk Scoring

Every important commit and pull request receives a risk score from:

**0 → 100**

|  Score | Risk     |
| -----: | -------- |
|   0–20 | Very Low |
|  21–40 | Low      |
|  41–60 | Medium   |
|  61–80 | High     |
| 81–100 | Critical |

The score can consider:

* Code change size
* File criticality
* Code complexity
* Historical instability
* Static analysis findings
* Test changes
* Merge conflicts
* Bug-fix patterns
* Reverts
* Repository activity

CommitLens does **not** claim that a commit definitely contains a bug.

Instead, it provides an:

> **AI-assisted engineering risk estimate**

with supporting evidence and confidence levels.

---

# 🐛 Potential Bug-Introducing Commits

CommitLens identifies commits that **may have introduced bugs**.

Signals can include:

* Large changes
* High-complexity modifications
* Changes to frequently broken modules
* Missing test changes
* Reverted commits
* Follow-up bug fixes
* Repeated changes to the same files
* Static analysis warnings
* Merge conflicts

Example:

```text
Commit: 8f32a91

Risk Score: 87 / 100
Confidence: High

Potential Impact:
Authentication session handling may behave incorrectly
under specific expiration conditions.

Recommended Action:
Review token expiration logic and add regression tests.
```

---

# 🔥 Code Hotspots

CommitLens identifies parts of the repository that deserve additional attention.

Hotspots can be ranked using:

* Change frequency
* Number of contributors
* Bug-fix frequency
* Complexity
* Risky commits
* Merge conflicts
* Code smells

Example:

```text
Authentication      ██████████ 91
Payments            █████████  86
User Management     █████      52
Notifications       ███        34
```

---

# 🔀 Merge Conflict Intelligence

CommitLens analyzes merge conflicts and identifies problematic areas.

It can show:

* Frequently conflicted files
* Conflicting branches
* Developers involved
* Conflict frequency
* High-conflict modules
* Historical conflict patterns

Example:

```text
src/auth/session.ts

Merge Conflicts: 14
Contributors: 6
Risk: High
```

---

# 👨‍💻 Developer Activity

CommitLens provides engineering activity insights such as:

* Commit activity
* Pull requests
* Review activity
* Frequently modified modules
* Risky changes
* Code ownership patterns

These metrics are designed for **engineering intelligence**, not employee performance evaluation.

For example:

> "This developer frequently contributes to the authentication module."

Instead of:

> "This developer is a poor programmer."

---

# 🧠 AI Repository Assistant

CommitLens includes an AI interface where developers can ask questions about their repository.

Example questions:

```text
Which commit is most risky this week?

Why is the authentication module risky?

Show me potential bug-introducing commits.

Which files are repository hotspots?

Which PRs should I review first?

Why is repository health decreasing?

Which modules have the highest merge conflict rate?
```

The AI should answer using actual repository data and provide supporting evidence.

---

# 📈 Dashboard

The main dashboard provides a high-level view of repository health.

### Repository Health

```text
Repository Health

78 / 100
```

### Key Metrics

```text
Risky Commits       12
Risky PRs            7
Code Smells         34
Merge Conflicts      9
```

### Dashboard Sections

* Risk Trend
* Top Risky Commits
* Top Risky Pull Requests
* Code Hotspots
* Merge Conflicts
* Code Smells
* AI Recommendations
* Recent Repository Activity

---

# 🏗️ Architecture

```text
                    ┌──────────────────┐
                    │      GitHub      │
                    └────────┬─────────┘
                             │
                             ▼
                  ┌─────────────────────┐
                  │ Repository Collector│
                  └──────────┬──────────┘
                             │
              ┌──────────────┼──────────────┐
              ▼              ▼              ▼
        ┌──────────┐   ┌──────────┐   ┌────────────┐
        │ Commits  │   │   PRs    │   │Code Changes│
        └────┬─────┘   └────┬─────┘   └─────┬──────┘
             │              │               │
             └──────────────┼───────────────┘
                            ▼
                  ┌───────────────────┐
                  │ Static Analysis   │
                  └─────────┬─────────┘
                            │
                            ▼
                 ┌─────────────────────┐
                 │ Historical Analysis │
                 └──────────┬──────────┘
                            │
                            ▼
                   ┌────────────────┐
                   │   AI Agents    │
                   └───────┬────────┘
                           │
                           ▼
                  ┌──────────────────┐
                  │ Risk Engine      │
                  └────────┬─────────┘
                           │
                           ▼
                  ┌──────────────────┐
                  │ Recommendations  │
                  └────────┬─────────┘
                           │
                           ▼
                  ┌──────────────────┐
                  │   SaaS Dashboard │
                  └──────────────────┘
```

---

# 🛠️ Technology Stack

## Frontend

* Next.js
* TypeScript
* Tailwind CSS
* shadcn/ui
* Recharts
* Lucide Icons

## Backend

* Python
* FastAPI

## Database

* PostgreSQL

## Firebase Authentication and Firestore

The frontend uses Firebase Authentication for email/password and GitHub sign-in. It stores each user's private profile at `users/{uid}` in Firestore; the existing FastAPI/PostgreSQL backend continues to store repository and analysis data.

1. Register a Web app in Firebase project `main-project-12914` and copy its API key, auth domain, and app ID into `frontend/.env.local` using `frontend/.env.example`.
2. In Firebase Authentication, enable **Email/Password** and **GitHub**. Configure the GitHub OAuth app with the callback URL shown by Firebase.
3. Create the project's Firestore database, then deploy the included owner-only profile rules from the repository root with `firebase deploy --only firestore:rules`.
4. Configure the backend's Google Application Default Credentials for `main-project-12914` (or set `GOOGLE_APPLICATION_CREDENTIALS` to a service-account key path kept outside the repository). The backend verifies Firebase ID tokens before issuing its API session.

## Background Processing

* Redis
* Celery / RQ

## AI

* Configurable LLM provider
* Agent-based analysis architecture
* Future ML risk prediction model

## Repository Integration

* GitHub REST API
* GitHub GraphQL API
* GitHub OAuth

## Static Analysis

Potential integrations:

* Semgrep
* ESLint
* Ruff
* Pylint
* Sonar-style metrics

---

# 📁 Project Structure

```text
commitlens/
│
├── frontend/
│   ├── app/
│   ├── components/
│   ├── dashboard/
│   └── lib/
│
├── backend/
│   ├── api/
│   ├── agents/
│   ├── ai/
│   ├── analyzers/
│   ├── github/
│   ├── models/
│   ├── services/
│   └── workers/
│
├── tests/
│
├── docs/
│
├── .env.example
├── docker-compose.yml
└── README.md
```

---

# 🔐 Security

CommitLens should follow security-first principles.

### Requirements

* Secure authentication
* GitHub OAuth
* Encrypted sensitive credentials
* Backend-only API secrets
* Organization-level authorization
* Multi-tenant data isolation
* Rate limiting
* Input validation
* SQL injection protection
* XSS protection
* Secure API design

GitHub access tokens and AI API keys must **never be exposed to the frontend**.

---

# ⚡ Incremental Analysis

CommitLens should not re-analyze an entire repository every time.

Example:

```text
Initial Analysis

10,000 commits
       ↓
Full analysis


New commits

10 new commits
       ↓
Analyze only new changes
       ↓
Update historical metrics
```

This makes the system more efficient for large repositories.

---

# 🔄 Continuous Monitoring

Future versions can support GitHub webhooks.

```text
New Commit
     ↓
GitHub Webhook
     ↓
Analysis Queue
     ↓
AI Agents
     ↓
Risk Assessment
     ↓
Dashboard Update
```

Teams could receive alerts when a high-risk change is detected.

---

# 🎯 MVP

The first version should focus on the core workflow:

```text
Landing Page
      ↓
Authentication
      ↓
Connect GitHub
      ↓
Select Repository
      ↓
Analyze Repository
      ↓
Commit Analysis
      ↓
PR Analysis
      ↓
Risk Scoring
      ↓
Repository Dashboard
      ↓
AI Recommendations
      ↓
AI Repository Chat
```

The MVP should prioritize a working end-to-end product over implementing every advanced feature.

---

# 🧪 Demo Mode

CommitLens should include a demo repository so users can experience the product without connecting GitHub.

The demo dataset should contain:

* 100+ commits
* Multiple pull requests
* Risky commits
* Bug-fix commits
* Reverted commits
* Code smells
* Merge conflicts
* Multiple developers
* Repository hotspots
* AI recommendations

Users should be able to select:

**"Try Demo"**

from the landing page.

---

# 💰 SaaS Model

### Free

* 1 repository
* Limited analysis
* Limited AI queries

### Pro

* Multiple repositories
* Advanced AI analysis
* Continuous monitoring
* Historical analytics
* Reports

### Team

* Multiple users
* Organization support
* Shared repositories
* Team analytics
* Advanced reports

Billing should be implemented modularly so payment providers can be added later.

---

# 🗺️ Roadmap

## Phase 1 — MVP

* [x] Product architecture
* [ ] Authentication
* [ ] GitHub integration
* [ ] Repository synchronization
* [ ] Commit analysis
* [ ] Pull request analysis
* [ ] Risk scoring
* [ ] Dashboard
* [ ] Demo repository
* [ ] AI recommendations

## Phase 2 — Intelligence

* [ ] Advanced historical correlation
* [ ] Code hotspot detection
* [ ] Merge conflict intelligence
* [ ] Static analysis integrations
* [ ] AI repository assistant
* [ ] Advanced reports

## Phase 3 — Agentic AI

* [ ] Autonomous repository monitoring
* [ ] GitHub webhooks
* [ ] Multi-agent orchestration
* [ ] Automatic investigation of risky commits
* [ ] Automated review recommendations
* [ ] Intelligent regression detection

## Phase 4 — Machine Learning

* [ ] Feature engineering
* [ ] Historical bug dataset
* [ ] Risk prediction model
* [ ] Commit classification
* [ ] Personalized repository risk models

---

# 🌟 Vision

CommitLens aims to become an **AI engineering intelligence layer for software teams**.

Instead of developers manually searching through thousands of commits to understand what went wrong, CommitLens continuously analyzes the evolution of the codebase and highlights the changes that deserve attention.

> **Understand every change. Detect risk earlier. Ship with confidence.**

---

# 📄 License

License information will be added as the project is finalized.

---

# 🤝 Contributing

Contributions, ideas, and feedback are welcome.

Future contribution guidelines will be provided as the project moves toward public release.

---

## ⭐ CommitLens

**AI that understands how your codebase changes.**
