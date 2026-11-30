from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .models import (
    ReleaseConfidenceReport,
    ReleaseNotesRequest,
    ReleaseNotesResponse,
    RemediationRequest,
    RovoAskRequest,
    RovoAskResponse,
)
from .release_notes import build_confluence_release_notes
from .rovo_agent import ask_rovo_agent
from .sample_data import fresh_scenarios
from .scoring import apply_remediation, compute_release_confidence

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
FORGE_MANIFEST_PATH = BASE_DIR.parent / "forge-app" / "manifest.yml"

app = FastAPI(
    title="ReleasePulse for Jira & Rovo — Interactive Judge Sandbox",
    version="1.0.0",
    description="Evaluate Jira sprint readiness, PR blast radius, and Confluence runbooks in real time.",
)

# In-memory scenario store (resettable via POST /api/releases/{id}/reset)
SCENARIOS = fresh_scenarios()


def _get_scenario(release_id: str):
    scenario = SCENARIOS.get(release_id)
    if not scenario:
        raise HTTPException(status_code=404, detail=f"Release '{release_id}' not found")
    return scenario


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "releasepulse-sandbox", "version": "1.0.0"}


@app.get("/api/releases")
def list_releases() -> list[dict[str, Any]]:
    items = []
    for scenario in SCENARIOS.values():
        report = compute_release_confidence(scenario)
        items.append(
            {
                "id": scenario.id,
                "name": scenario.name,
                "version": scenario.version,
                "sprint_name": scenario.sprint_name,
                "owner_team": scenario.owner_team,
                "target_window": scenario.target_window,
                "score": report.score,
                "grade": report.grade,
                "flag_count": len(report.flags),
            }
        )
    return items


@app.get("/api/releases/{release_id}")
def get_release(release_id: str) -> dict[str, Any]:
    scenario = _get_scenario(release_id)
    report: ReleaseConfidenceReport = compute_release_confidence(scenario)
    return {"release": scenario.model_dump(), "report": report.model_dump()}


@app.post("/api/releases/{release_id}/remediate")
def remediate_release(release_id: str, req: RemediationRequest) -> dict[str, Any]:
    scenario = _get_scenario(release_id)
    before = compute_release_confidence(scenario)
    changed = apply_remediation(scenario, req.action_key, req.entity_id)
    if not changed:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown remediation '{req.action_key}' for entity '{req.entity_id}'",
        )
    after = compute_release_confidence(scenario)
    return {
        "applied": True,
        "score_before": before.score,
        "score_after": after.score,
        "delta": after.score - before.score,
        "release": scenario.model_dump(),
        "report": after.model_dump(),
    }


@app.post("/api/releases/{release_id}/reset")
def reset_release(release_id: str) -> dict[str, Any]:
    defaults = fresh_scenarios()
    if release_id not in defaults:
        raise HTTPException(status_code=404, detail=f"Release '{release_id}' not found")
    SCENARIOS[release_id] = defaults[release_id]
    report = compute_release_confidence(SCENARIOS[release_id])
    return {"reset": True, "release": SCENARIOS[release_id].model_dump(), "report": report.model_dump()}


@app.post("/api/releases/{release_id}/rovo/ask", response_model=RovoAskResponse)
def rovo_ask(release_id: str, req: RovoAskRequest) -> RovoAskResponse:
    scenario = _get_scenario(release_id)
    report = compute_release_confidence(scenario)
    return ask_rovo_agent(scenario, report, req.question, req.action)


@app.post("/api/releases/{release_id}/release-notes", response_model=ReleaseNotesResponse)
def generate_release_notes(release_id: str, req: ReleaseNotesRequest) -> ReleaseNotesResponse:
    scenario = _get_scenario(release_id)
    report = compute_release_confidence(scenario)
    return build_confluence_release_notes(
        scenario,
        report,
        space_key=req.space_key,
        include_risk_checklist=req.include_risk_checklist,
    )


@app.get("/api/inspector/forge-manifest")
def inspector_forge_manifest() -> dict[str, Any]:
    if not FORGE_MANIFEST_PATH.exists():
        raise HTTPException(status_code=404, detail="Forge manifest.yml not found")
    raw = yaml.safe_load(FORGE_MANIFEST_PATH.read_text(encoding="utf-8"))
    modules = raw.get("modules", {})
    return {
        "runtime": raw.get("app", {}).get("runtime", {}).get("name"),
        "app_id": raw.get("app", {}).get("id"),
        "scopes": raw.get("permissions", {}).get("scopes", []),
        "external_fetch": raw.get("permissions", {}).get("external", {}).get("fetch", {}).get("backend", []),
        "modules": {
            "jira_issue_panels": [m["key"] for m in modules.get("jira:issuePanel", [])],
            "jira_dashboard_gadgets": [m["key"] for m in modules.get("jira:dashboardGadget", [])],
            "rovo_agents": [m["name"] for m in modules.get("rovo:agent", [])],
            "rovo_actions": [
                {"key": a["key"], "verb": a["actionVerb"], "name": a["name"]}
                for a in modules.get("action", [])
            ],
            "functions": [f["key"] for f in modules.get("function", [])],
        },
    }


if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
def serve_index():
    return FileResponse(STATIC_DIR / "index.html")
