from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "web-sandbox"))

from app.models import ConfluenceRunbook, JiraIssue, PullRequest, ReleaseScenario
from app.sample_data import fresh_scenarios
from app.scoring import apply_remediation, compute_release_confidence


def test_payments_scenario_starts_as_hold_with_expected_flags():
    scenarios = fresh_scenarios()
    payments = scenarios["release-2.14-payments"]
    report = compute_release_confidence(payments)

    assert 0 <= report.score < 65
    assert report.grade == "HOLD"
    assert sum(p.score for p in report.breakdown) == report.score

    flag_titles = [f.title for f in report.flags]
    assert any("Missing rollback plan on PAY-412" in t for t in flag_titles)
    assert any("High blast-radius PR: PR-884" in t for t in flag_titles)
    assert any("Stale Confluence runbook: RB-19" in t for t in flag_titles)


def test_mobile_auth_scenario_is_ready_to_ship():
    scenarios = fresh_scenarios()
    auth = scenarios["release-2.16-mobile-auth"]
    report = compute_release_confidence(auth)

    assert report.score >= 85
    assert report.grade == "SHIP"
    assert report.flags == []


def test_remediating_all_gaps_lifts_payments_from_hold_to_ship():
    scenarios = fresh_scenarios()
    payments = scenarios["release-2.14-payments"]
    before = compute_release_confidence(payments)
    assert before.grade == "HOLD"

    for flag in before.flags:
        if flag.action_key:
            assert apply_remediation(payments, flag.action_key, flag.entity_id) is True

    after = compute_release_confidence(payments)
    assert after.score == 100
    assert after.grade == "SHIP"
    assert after.flags == []


def test_ci_failure_and_empty_sprint_edge_cases():
    empty_release = ReleaseScenario(
        id="empty",
        name="Empty Sprint",
        version="v0.0.1",
        sprint_name="Sprint 0",
        target_window="TBD",
        owner_team="Core",
        summary="No changes",
        issues=[],
        pull_requests=[],
        runbooks=[],
    )
    empty_report = compute_release_confidence(empty_release)
    assert empty_report.score == 100
    assert empty_report.grade == "SHIP"

    failing_ci_release = ReleaseScenario(
        id="ci-fail",
        name="Broken CI",
        version="v1.0.0",
        sprint_name="Sprint 1",
        target_window="Now",
        owner_team="Core",
        summary="Failing pipeline test",
        issues=[
            JiraIssue(
                key="CORE-1",
                summary="Ship payment retry",
                priority="P0",
                status="Blocked",
                assignee="Dev",
                qa_signed_off=False,
                requires_rollback_plan=True,
                has_rollback_plan=False,
            )
        ],
        pull_requests=[
            PullRequest(
                id="PR-1",
                title="Big refactor",
                repo="acme/core",
                author="Dev",
                files_changed=30,
                lines_changed=1500,
                services_touched=["a", "b", "c"],
                senior_reviewer_approved=False,
                ci_status="failed",
                behind_feature_flag=False,
            )
        ],
        runbooks=[
            ConfluenceRunbook(
                id="RB-1",
                title="Old Runbook",
                owner="SRE",
                days_since_updated=95,
                rollback_drill_tested=False,
            )
        ],
    )
    bad_report = compute_release_confidence(failing_ci_release)
    assert 0 <= bad_report.score <= 40
    assert bad_report.grade == "HOLD"
    assert any(f.category == "ci_signal" for f in bad_report.flags)
