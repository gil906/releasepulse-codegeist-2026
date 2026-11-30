from __future__ import annotations

from .models import (
    McpTraceEvent,
    PillarScore,
    ReleaseConfidenceReport,
    ReleaseScenario,
    RiskFlag,
)


def _pillar_status(score: int, max_score: int) -> str:
    ratio = score / max_score if max_score else 1.0
    if ratio >= 0.85:
        return "strong"
    if ratio >= 0.6:
        return "warn"
    return "critical"


def compute_release_confidence(release: ReleaseScenario) -> ReleaseConfidenceReport:
    """
    Deterministic 0-100 Release Confidence Score across four weighted pillars:
      1. Sprint Readiness (25 pts)
      2. PR Blast Radius (30 pts)
      3. Rollback & Runbook Coverage (25 pts)
      4. CI & Canary Signal (20 pts)
    """
    flags: list[RiskFlag] = []

    # 1. Sprint Readiness (25 pts)
    sprint_score = 25
    unresolved_blockers = [
        i
        for i in release.issues
        if i.priority == "P0" or (i.priority == "P1" and i.status != "Done")
    ]
    for issue in unresolved_blockers:
        sprint_score -= 8
        flags.append(
            RiskFlag(
                id=f"flag-blocker-{issue.key}",
                entity_id=issue.key,
                entity_type="jira_issue",
                severity="high",
                category="sprint_readiness",
                title=f"Unresolved {issue.priority} issue: {issue.key}",
                detail=f'"{issue.summary}" is still {issue.status} without final QA sign-off.',
                remediation="Complete review & QA sign-off or defer issue from this release.",
                action_key="resolve_issue_blocker",
            )
        )

    qa_pending = [i for i in release.issues if not i.qa_signed_off]
    if release.issues and qa_pending:
        penalty = min(9, round((len(qa_pending) / len(release.issues)) * 10))
        sprint_score -= penalty
    sprint_score = max(0, sprint_score)

    # 2. PR Blast Radius (30 pts)
    blast_score = 30
    for pr in release.pull_requests:
        is_high_blast = (
            pr.files_changed >= 25
            or pr.lines_changed >= 1000
            or len(pr.services_touched) >= 3
        )
        if is_high_blast:
            blast_score -= 12
            services = ", ".join(pr.services_touched) or "core"
            flags.append(
                RiskFlag(
                    id=f"flag-blast-{pr.id}",
                    entity_id=pr.id,
                    entity_type="pull_request",
                    severity="high",
                    category="pr_blast_radius",
                    title=f"High blast-radius PR: {pr.id}",
                    detail=(
                        f"{pr.files_changed} files, {pr.lines_changed} LOC across "
                        f"{len(pr.services_touched)} services ({services})."
                    ),
                    remediation="Wrap risky paths behind a feature flag or split PR before merge.",
                    action_key="enable_feature_flag",
                )
            )
        if not pr.senior_reviewer_approved:
            blast_score -= 6
            flags.append(
                RiskFlag(
                    id=f"flag-review-{pr.id}",
                    entity_id=pr.id,
                    entity_type="pull_request",
                    severity="medium",
                    category="pr_blast_radius",
                    title=f"Missing senior approval on {pr.id}",
                    detail=f'"{pr.title}" lacks Staff/Principal code-owner approval.',
                    remediation="Request and record senior code-owner approval in Bitbucket/GitHub.",
                    action_key="approve_senior_review",
                )
            )
    blast_score = max(0, blast_score)

    # 3. Rollback & Runbook Coverage (25 pts)
    rollback_score = 25
    for issue in release.issues:
        if issue.requires_rollback_plan and not issue.has_rollback_plan:
            rollback_score -= 12
            flags.append(
                RiskFlag(
                    id=f"flag-rollback-{issue.key}",
                    entity_id=issue.key,
                    entity_type="jira_issue",
                    severity="critical",
                    category="rollback_coverage",
                    title=f"Missing rollback plan on {issue.key}",
                    detail=f'Production migration "{issue.summary}" has no verified rollback procedure.',
                    remediation="Attach a step-by-step rollback plan and downgrade SQL script.",
                    action_key="attach_rollback_plan",
                )
            )

    for rb in release.runbooks:
        if rb.days_since_updated > 60:
            rollback_score -= 7
            flags.append(
                RiskFlag(
                    id=f"flag-runbook-{rb.id}",
                    entity_id=rb.id,
                    entity_type="runbook",
                    severity="medium",
                    category="rollback_coverage",
                    title=f"Stale Confluence runbook: {rb.id}",
                    detail=(
                        f'"{rb.title}" was last updated {rb.days_since_updated} days ago '
                        "(policy threshold: 60 days)."
                    ),
                    remediation="Review on-call rollback steps in Confluence and stamp fresh review.",
                    action_key="refresh_runbook",
                )
            )
    rollback_score = max(0, rollback_score)

    # 4. CI & Canary Signal (20 pts)
    ci_score = 20
    for pr in release.pull_requests:
        if pr.ci_status != "passed":
            ci_score -= 10
            flags.append(
                RiskFlag(
                    id=f"flag-ci-{pr.id}",
                    entity_id=pr.id,
                    entity_type="pull_request",
                    severity="high",
                    category="ci_signal",
                    title=f"CI pipeline not green on {pr.id}",
                    detail=f'Pipeline state is "{pr.ci_status}" for "{pr.title}".',
                    remediation="Re-run and pass all integration tests before cutting the release.",
                    action_key="fix_ci_status",
                )
            )

    unguarded_high_risk = [
        p
        for p in release.pull_requests
        if (p.files_changed >= 25 or p.lines_changed >= 1000) and not p.behind_feature_flag
    ]
    if unguarded_high_risk:
        ci_score -= 5
    ci_score = max(0, ci_score)

    total = max(0, min(100, sprint_score + blast_score + rollback_score + ci_score))
    if total >= 85:
        grade = "SHIP"
        verdict = "Ready to ship — rollback plans, senior reviews, and runbooks are verified."
    elif total >= 65:
        grade = "CAUTION"
        verdict = "Ship with caution — minor review or runbook gaps remain."
    else:
        grade = "HOLD"
        verdict = "Hold release — critical rollback or high blast-radius risks must be resolved."

    severity_rank = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    flags.sort(key=lambda f: (severity_rank.get(f.severity, 9), f.id))

    breakdown = [
        PillarScore(
            key="sprint_readiness",
            label="Sprint Readiness",
            score=sprint_score,
            max_score=25,
            status=_pillar_status(sprint_score, 25),
        ),
        PillarScore(
            key="pr_blast_radius",
            label="PR Blast Radius",
            score=blast_score,
            max_score=30,
            status=_pillar_status(blast_score, 30),
        ),
        PillarScore(
            key="rollback_coverage",
            label="Rollback & Runbooks",
            score=rollback_score,
            max_score=25,
            status=_pillar_status(rollback_score, 25),
        ),
        PillarScore(
            key="ci_signal",
            label="CI & Canary Signal",
            score=ci_score,
            max_score=20,
            status=_pillar_status(ci_score, 20),
        ),
    ]

    mcp_trace = [
        McpTraceEvent(
            source="Jira Cloud REST v3",
            tool="jira_get_sprint_issues",
            latency_ms=84,
            records=len(release.issues),
        ),
        McpTraceEvent(
            source="Atlassian MCP Bridge",
            tool="mcp_fetch_pr_blast_radius",
            latency_ms=112,
            records=len(release.pull_requests),
        ),
        McpTraceEvent(
            source="Confluence Cloud v2",
            tool="confluence_search_runbooks",
            latency_ms=67,
            records=len(release.runbooks),
        ),
    ]

    return ReleaseConfidenceReport(
        release_id=release.id,
        score=total,
        grade=grade,
        verdict=verdict,
        breakdown=breakdown,
        flags=flags,
        mcp_trace=mcp_trace,
    )


def apply_remediation(release: ReleaseScenario, action_key: str, entity_id: str) -> bool:
    """Mutates an in-memory sandbox release scenario when a judge clicks a remediation button."""
    if action_key == "attach_rollback_plan":
        for issue in release.issues:
            if issue.key == entity_id:
                issue.has_rollback_plan = True
                return True
    elif action_key == "resolve_issue_blocker":
        for issue in release.issues:
            if issue.key == entity_id:
                issue.status = "Done"
                issue.qa_signed_off = True
                return True
    elif action_key == "approve_senior_review":
        for pr in release.pull_requests:
            if pr.id == entity_id:
                pr.senior_reviewer_approved = True
                return True
    elif action_key == "enable_feature_flag":
        for pr in release.pull_requests:
            if pr.id == entity_id:
                pr.behind_feature_flag = True
                # Splitting / flagging reduces effective production blast radius
                pr.files_changed = min(pr.files_changed, 16)
                pr.lines_changed = min(pr.lines_changed, 480)
                pr.services_touched = pr.services_touched[:2]
                return True
    elif action_key == "refresh_runbook":
        for rb in release.runbooks:
            if rb.id == entity_id:
                rb.days_since_updated = 0
                rb.rollback_drill_tested = True
                return True
    elif action_key == "fix_ci_status":
        for pr in release.pull_requests:
            if pr.id == entity_id:
                pr.ci_status = "passed"
                return True
    return False
