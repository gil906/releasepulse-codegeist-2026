# ReleasePulse for Jira & Rovo

**Engineering leads shouldn't have to hunt across 12 Jira tickets, 8 pull requests, and stale Confluence pages five minutes before a production release just to guess whether it is safe to ship.**

**ReleasePulse** is an Atlassian Forge app for **Jira Cloud, Confluence, Rovo, and the Atlassian MCP Context Bridge**—paired with a zero-setup **Interactive Judge Sandbox**—that computes a live **Release Confidence Score (0–100)**, flags missing rollback plans and high-blast-radius PRs, answers natural-language release questions via **Rovo Agent Actions**, and generates one-click **Confluence release notes**.

- **Live Interactive Sandbox:** https://releasepulse.gilbertcv.com
- **Demo Video (1080p HD):** https://youtu.be/yxqZUDKfCto

![ReleasePulse Pre-Flight Launch Console](docs/images/01-cover.jpg)

### Visual Overview

| Pre-Flight Confidence Gate | Release Team Workflow | Modular Forge & Rovo Architecture |
| :---: | :---: | :---: |
| ![ReleasePulse Pre-Flight Console](docs/images/01-cover.jpg) | ![ReleasePulse Engineering Workflow](docs/images/02-workflow.jpg) | ![ReleasePulse Architecture Diorama](docs/images/03-architecture.jpg) |

---

## How It Works in 30 Seconds

| Step | What You Do | What ReleasePulse Does |
| :--- | :--- | :--- |
| **1. Pick a Release Sprint** | Open a Jira Issue, Dashboard Gadget, or the Interactive Judge Sandbox. | Pulls sprint issues (Jira REST v3), linked PR diff metrics (Atlassian MCP Bridge), and runbook age (Confluence v2). |
| **2. Inspect & Fix Risk Gaps** | Review the **0–100 Release Confidence Score** and hover any entity pill (`PAY-412`, `PR-884`, `RB-19`). | Cross-highlights linked issues, PRs, and runbooks; flags missing rollback plans, unreviewed high-blast-radius PRs, and stale runbooks. |
| **3. Ask Rovo & Publish Notes** | Ask **ReleasePulse Advisor** *"Can we ship today?"* and click **Generate Confluence Notes**. | Invokes Forge Rovo Actions (`analyze-release-risk`, `flag-rollback-gaps`, `generate-release-notes`) and outputs ready-to-publish Confluence Storage XML & Markdown. |

---

## Why Not Just Use a Release Checklist Spreadsheet?

| Capability | Manual Checklist / Ctrl+F | ReleasePulse for Jira & Rovo |
| :--- | :--- | :--- |
| **Cross-Tool Context** | Copy-paste between Jira, Bitbucket/GitHub, and Confluence | Live hydration via Forge APIs + Atlassian MCP Context Bridge |
| **PR Blast Radius Detection** | Invisible until after an outage | Scores files changed, LOC, services touched, senior review, and feature flags |
| **Runbook Freshness** | Stale 4-month-old rollback docs go unnoticed | Automatically flags Confluence runbooks older than 60 days |
| **Interactive Q&A** | Ping three engineers in Slack | Ask **Rovo Agent** directly in Jira/Confluence with entity-level citations |
| **Release Notes** | 30 minutes of manual formatting every sprint | One-click Markdown + Confluence Storage XML with live Confidence badge |

---

## What Happens If Something Goes Wrong?

| Failure Scenario | ReleasePulse Behavior |
| :--- | :--- |
| **Atlassian MCP endpoint unreachable or slow** | Gracefully degrades to cached Jira/Confluence context, logs `degraded` status in the Inspector Drawer trace, and never blocks Jira UI rendering. |
| **Empty sprint or unlinked PRs** | Produces a deterministic baseline score without throwing null-reference errors and notes missing links cleanly. |
| **Failing CI or missing rollback plan** | Automatically drops grade to `HOLD` (< 65), surfaces critical red flags at the top, and embeds unchecked blockers directly into Confluence release notes. |
| **Judge has no Jira Cloud test tenant** | Interactive Judge Sandbox (`web-sandbox/`) runs the exact same scoring engine, Rovo actions, and manifest inspector locally or in Docker in under 15 seconds. |

---

## Judge Verification in Under 2 Minutes

### Option A: Run the Interactive Judge Sandbox (Docker)
```bash
docker build -f web-sandbox/Dockerfile -t releasepulse-sandbox .
docker run --rm -p 8000:8000 releasepulse-sandbox
```
1. Open `http://localhost:8000` (and verify `http://localhost:8000/health` returns `{"status":"ok"}`).
2. Confirm **Payments Checkout v2.14** starts at **HOLD** with critical flags on `PAY-412`, `PR-884`, and `RB-19`.
3. Hover any colored entity pill (`PAY-412`, `PR-884`, `RB-19`) and watch linked context rows and risk flags highlight simultaneously.
4. Click **Fix Gap** on the risk flags and watch the Release Confidence Ring animate live from **HOLD → SHIP (100/100)**.
5. Click **Biggest blast-radius PR?** in the Rovo Agent panel to invoke `analyze-release-risk`, then click **Generate Confluence Notes** to inspect Markdown and Confluence Storage XML.
6. Click **`•••`** in the top-right bar to open the **Forge · Rovo · MCP Inspector Drawer** and inspect the live parsed `forge-app/manifest.yml`.

### Option B: Deploy the Real Forge App to Jira Cloud (3 Steps)
```bash
cd forge-app
npm install
forge deploy && forge install --product jira
```

---

## Project Structure

```text
├── forge-app/                  # Native Atlassian Forge App (Node.js 22.x)
│   ├── manifest.yml            # Jira Issue Panel, Dashboard Gadget, Rovo Agent, 4 Actions, MCP scopes
│   ├── package.json
│   └── src/
│       ├── index.js            # Forge resolver + Rovo action handlers
│       ├── scoring.js          # Shared 0-100 Release Confidence scoring engine
│       ├── mcp-bridge.js       # Atlassian Remote MCP & Jira/Confluence context aggregator
│       └── frontend/
│           ├── issue-panel.jsx
│           └── dashboard-gadget.jsx
├── web-sandbox/                # Live Hosted Interactive Judge Sandbox (FastAPI + SPA)
│   ├── Dockerfile              # Exposes port 8000 with /health check
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py             # REST API + Forge manifest inspector + SPA server
│   │   ├── models.py           # Pydantic schemas
│   │   ├── scoring.py          # Deterministic 4-pillar confidence engine
│   │   ├── rovo_agent.py       # Interactive Rovo Agent Q&A & Forge action simulator
│   │   ├── release_notes.py    # Confluence Markdown + Storage XML generator
│   │   └── sample_data.py      # 3 switchable sprint release scenarios
│   └── static/                 # Calm executive UI (Dark/Light, 0px overflow, Inspector Drawer)
├── tests/                      # Full pytest suite (scoring, Rovo, API, Forge manifest schema)
├── demo/narration.txt          # Pure spoken founder walkthrough script
├── SUBMISSION.md               # Devpost submission write-up
└── LICENSE                     # MIT License
```

## Running Tests

```bash
docker run --rm releasepulse-sandbox pytest -v /workspace/tests
```

## License

MIT — see [LICENSE](./LICENSE).
