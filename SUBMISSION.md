# ReleasePulse for Jira & Rovo — Codegeist 2026 Submission

- **Live Interactive Sandbox:** https://releasepulse.gilbertcv.com
- **Demo Video (1080p HD):** https://youtu.be/747O8J1VXhI
- **GitHub Repository:** https://github.com/gil906/releasepulse-codegeist-2026

## Inspiration

Every Thursday afternoon before a production cut, engineering leads play detective: opening a dozen Jira tickets to see if QA signed off, skimming pull requests to spot giant database migrations, and digging through Confluence to check whether the rollback runbook was updated this quarter. Critical release context already lives across Atlassian tools, but it is fragmented—so teams either ship blind or burn hours in go/no-go meetings.

We built **ReleasePulse for Jira & Rovo** to turn fragmented sprint, code, and runbook signals into one clear, actionable **Release Confidence Score (0–100)** directly inside Jira, Confluence, and Rovo.

---

## How It Works in 30 Seconds

| Step | Action | Outcome |
| :--- | :--- | :--- |
| **1. Hydrate Context** | Select a sprint release in Jira or the Judge Sandbox. | Aggregates Jira sprint issues, linked PR diff blast radius via the Atlassian MCP Context Bridge, and Confluence runbook freshness. |
| **2. Spot & Fix Gaps** | Hover entity pills (`PAY-412`, `PR-884`, `RB-19`) and click **Fix Gap**. | Cross-panel hover highlights link every risk flag to its exact Jira issue, PR, or Confluence runbook; remediating gaps recalculates the 0–100 score live. |
| **3. Ask Rovo & Publish** | Ask **ReleasePulse Advisor** *"Can we ship today?"* and click **Generate Confluence Notes**. | Invokes Rovo Forge Actions (`analyze-release-risk`, `flag-rollback-gaps`, `generate-release-notes`) and produces copy-ready Confluence Storage XML and Markdown. |

---

## What It Does

- **Weighted Release Confidence Engine (0–100):** Scores every release across four transparent pillars: **Sprint Readiness (25 pts)**, **PR Blast Radius (30 pts)**, **Rollback & Runbook Coverage (25 pts)**, and **CI & Canary Signal (20 pts)**, assigning a clear `SHIP` (85+), `CAUTION` (65–84), or `HOLD` (<65) verdict.
- **Native Atlassian Forge App (`forge-app/`):** Ships a `jira:issuePanel`, `jira:dashboardGadget`, `rovo:agent` (**ReleasePulse Advisor**), four typed `action` triggers (`analyze-release-risk`, `flag-rollback-gaps`, `generate-release-notes`, `fetch-mcp-context`), and an Atlassian MCP Context Bridge (`https://mcp.atlassian.com`).
- **Interactive Judge Sandbox (`web-sandbox/`):** A FastAPI + executive SPA containerized on port `8000` with `/health` so judges can experience the full workflow in 30 seconds without provisioning a Jira Cloud tenant first.
- **Calm Executive UI:** Minimal top hero bar, collapsible 3-step onboarding banner, animated circular confidence ring, cross-panel entity hover linking, dark/light themes, slide-over `•••` Inspector Drawer for Forge/MCP diagnostics, and verified `0px` horizontal overflow across Desktop (`1440×900`), Mobile (`390×844`), and unfolded Galaxy Z Fold7 (`884×1104`).

---

## Why Not Just Use a Spreadsheet or Ctrl+F?

| Challenge | Manual Checklist / Ctrl+F | ReleasePulse for Jira & Rovo |
| :--- | :--- | :--- |
| **Hidden Blast Radius** | A 1,840-line PR across 4 services looks like any other link | Automatically flags PRs exceeding file, LOC, or service thresholds |
| **Missing Rollback Plans** | Discovered during a P1 incident | Surfaces critical `HOLD` flags before deployment |
| **Stale Confluence Runbooks** | Nobody checks last-modified dates | Flags any linked runbook older than 60 days |
| **Go/No-Go Alignment** | Manual status pings across teams | Rovo Agent answers release questions with live entity citations |

---

## What Happens If Something Goes Wrong?

| Failure Mode | How ReleasePulse Handles It |
| :--- | :--- |
| **MCP Bridge timeout or error** | Falls back cleanly to available Jira/Confluence metadata and records `degraded` telemetry in the Inspector Drawer without breaking the UI. |
| **Missing Jira/PR links** | Scores deterministically without crashes and clearly reports zero linked artifacts. |
| **Failing CI or unapproved PR** | Forces actionable `high`/`critical` flags and embeds them as unchecked items in generated Confluence release notes. |

---

## How We Built It

- **Atlassian Forge (`nodejs22.x`):** `forge-app/manifest.yml` declares the Jira Issue Panel, Dashboard Gadget, Rovo Agent, four Action modules, Forge UI Kit React components (`@forge/react`), and Atlassian MCP backend fetch permissions.
- **Shared Deterministic Scoring Engine:** Implemented in both JavaScript (`forge-app/src/scoring.js`) and Python (`web-sandbox/app/scoring.py`) so Jira Cloud and the Judge Sandbox yield identical scores and risk flags.
- **Interactive Judge Sandbox:** Built with Python 3.11, FastAPI, Pydantic v2, vanilla ES modules, and responsive CSS Grid/Flexbox with zero external frontend CDN dependencies.
- **Automated Verification:** Covered by `pytest` suites validating the confidence scoring math, Rovo action routing, FastAPI endpoints, and real YAML schema + handler-export integrity of `forge-app/manifest.yml`.

---

## Challenges We Ran Into

1. **Balancing Executive Clarity with Developer Depth:** Early drafts crowded the main screen with MCP traces and manifest tables. Moving Forge/MCP diagnostics into a slide-over `•••` Inspector Drawer kept the primary workspace calm while preserving full judge transparency.
2. **Keeping Forge and Sandbox Scoring 100% Consistent:** We mirrored the four-pillar scoring rules and severity ranking identically across `forge-app/src/scoring.js` and `web-sandbox/app/scoring.py` and verified both via automated tests.

---

## Accomplishments That We're Proud Of

- A real, schema-validated Atlassian Forge app with Jira Issue Panel, Dashboard Gadget, Rovo Agent, four Action triggers, and MCP Context Bridge.
- A zero-friction Judge Sandbox where judges can toggle real remediations and watch a blocked `HOLD` release climb live to `100/100 SHIP`.
- Cross-panel entity hover linking connecting Jira keys, PR IDs, Confluence runbooks, risk flags, and Rovo citations.

---

## What We Learned

Combining deterministic release-gate math with conversational Rovo Agent actions gives teams the best of both worlds: trustworthy, auditable 0–100 scores alongside instant natural-language explanations and one-click Confluence documentation.

---

## What's Next for ReleasePulse

- Live Bitbucket Pipelines and GitHub Actions webhook ingestion for real-time canary rollback triggers.
- Custom per-team pillar weights stored in Forge Storage API.
- Automated Slack/Teams go-no-go digest cards triggered when a sprint crosses the 85-point `SHIP` threshold.
