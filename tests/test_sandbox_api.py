from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "web-sandbox"))

from app.main import app

client = TestClient(app)


def test_health_endpoint():
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["service"] == "releasepulse-sandbox"


def test_list_and_fetch_releases():
    res = client.get("/api/releases")
    assert res.status_code == 200
    items = res.json()
    assert len(items) == 3
    ids = {i["id"] for i in items}
    assert "release-2.14-payments" in ids

    detail = client.get("/api/releases/release-2.14-payments")
    assert detail.status_code == 200
    payload = detail.json()
    assert payload["release"]["id"] == "release-2.14-payments"
    assert payload["report"]["grade"] == "HOLD"


def test_remediate_and_reset_flow():
    # Ensure clean baseline first
    reset = client.post("/api/releases/release-2.14-payments/reset")
    assert reset.status_code == 200
    base_score = reset.json()["report"]["score"]

    fix = client.post(
        "/api/releases/release-2.14-payments/remediate",
        json={"action_key": "attach_rollback_plan", "entity_id": "PAY-412"},
    )
    assert fix.status_code == 200
    data = fix.json()
    assert data["applied"] is True
    assert data["score_after"] > base_score
    assert data["delta"] > 0

    # Reset back to initial state
    reset2 = client.post("/api/releases/release-2.14-payments/reset")
    assert reset2.status_code == 200
    assert reset2.json()["report"]["score"] == base_score


def test_rovo_ask_and_release_notes_endpoints():
    rovo = client.post(
        "/api/releases/release-2.14-payments/rovo/ask",
        json={"question": "Can we ship this release today?"},
    )
    assert rovo.status_code == 200
    rbody = rovo.json()
    assert rbody["action_invoked"] == "analyze-release-risk"
    assert len(rbody["cited_entities"]) >= 1

    notes = client.post(
        "/api/releases/release-2.14-payments/release-notes",
        json={"space_key": "ENG", "include_risk_checklist": True},
    )
    assert notes.status_code == 200
    nbody = notes.json()
    assert nbody["space_key"] == "ENG"
    assert "Payments Checkout v2.14" in nbody["markdown"]


def test_inspector_manifest_and_spa_index_and_404():
    manifest = client.get("/api/inspector/forge-manifest")
    assert manifest.status_code == 200
    mbody = manifest.json()
    assert mbody["runtime"] == "nodejs22.x"
    assert "releasepulse-issue-panel" in mbody["modules"]["jira_issue_panels"]

    spa = client.get("/")
    assert spa.status_code == 200
    assert "ReleasePulse" in spa.text

    missing = client.get("/api/releases/does-not-exist")
    assert missing.status_code == 404
