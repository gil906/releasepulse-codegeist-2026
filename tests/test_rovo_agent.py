from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "web-sandbox"))

from app.release_notes import build_confluence_release_notes
from app.rovo_agent import ask_rovo_agent
from app.sample_data import fresh_scenarios
from app.scoring import compute_release_confidence


def test_rovo_identifies_missing_rollback_and_stale_runbooks():
    release = fresh_scenarios()["release-2.14-payments"]
    report = compute_release_confidence(release)

    res = ask_rovo_agent(release, report, "Which rollback plans or runbooks are missing?")
    assert res.action_invoked == "flag-rollback-gaps"
    assert "PAY-412" in res.cited_entities
    assert "RB-19" in res.cited_entities
    assert "rollback" in res.answer.lower()


def test_rovo_identifies_largest_blast_radius_pr():
    release = fresh_scenarios()["release-2.14-payments"]
    report = compute_release_confidence(release)

    res = ask_rovo_agent(release, report, "Which PR has the biggest blast radius?")
    assert res.action_invoked == "analyze-release-risk"
    assert "PR-884" in res.cited_entities
    assert "1840" in res.answer


def test_rovo_explicit_mcp_context_action():
    release = fresh_scenarios()["release-2.15-search"]
    report = compute_release_confidence(release)

    res = ask_rovo_agent(release, report, "Show sources", action="fetch-mcp-context")
    assert res.action_invoked == "fetch-mcp-context"
    assert "Jira Cloud REST v3" in res.answer
    assert "Atlassian MCP Bridge" in res.answer


def test_confluence_release_notes_contains_markdown_and_storage_xml():
    release = fresh_scenarios()["release-2.14-payments"]
    report = compute_release_confidence(release)

    notes = build_confluence_release_notes(release, report, space_key="PAY", include_risk_checklist=True)
    assert notes.space_key == "PAY"
    assert "PAY-412" in notes.markdown
    assert "Pre-Ship Risk & Rollback Checklist" in notes.markdown
    assert '<ac:structured-macro ac:name="status">' in notes.confluence_storage_html
    assert "Confidence" in notes.confluence_storage_html
