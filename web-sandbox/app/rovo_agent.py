from __future__ import annotations

from .models import ReleaseConfidenceReport, ReleaseScenario, RovoAskResponse
from .release_notes import build_confluence_release_notes


def ask_rovo_agent(
    release: ReleaseScenario,
    report: ReleaseConfidenceReport,
    question: str,
    action: str = "auto",
) -> RovoAskResponse:
    q = question.strip().lower()

    # Determine which Rovo Forge Action to invoke
    if action != "auto":
        chosen_action = action
    elif any(k in q for k in ("note", "confluence", "changelog", "summary", "publish")):
        chosen_action = "generate-release-notes"
    elif any(k in q for k in ("rollback", "runbook", "gap", "missing", "stale")):
        chosen_action = "flag-rollback-gaps"
    elif any(k in q for k in ("mcp", "context", "bridge", "source", "trace")):
        chosen_action = "fetch-mcp-context"
    else:
        chosen_action = "analyze-release-risk"

    cited: list[str] = []

    if chosen_action == "generate-release-notes":
        notes = build_confluence_release_notes(release, report)
        cited = [i.key for i in release.issues] + [rb.id for rb in release.runbooks]
        answer = (
            f"Drafted Confluence release notes for **{release.name} ({release.version})** "
            f"in space `{notes.space_key}` with Confidence Score **{report.score}/100 ({report.grade})**. "
            f"Included {len(release.issues)} Jira issues, {len(release.pull_requests)} linked PRs, and "
            f"{len(report.flags)} checklist item(s). Click **Publish Release Notes** to copy Markdown or Confluence Storage XML."
        )
        followups = [
            "Which rollback plans are still missing?",
            "Which PR has the biggest blast radius?",
            "Show the Atlassian MCP context trace.",
        ]

    elif chosen_action == "flag-rollback-gaps":
        rollback_flags = [
            f for f in report.flags if f.category in ("rollback_coverage", "pr_blast_radius")
        ]
        if rollback_flags:
            cited = list(dict.fromkeys(f.entity_id for f in rollback_flags))
            bullets = "\n".join(
                f"• **{f.entity_id}** ({f.severity.upper()}): {f.title} — {f.remediation}"
                for f in rollback_flags
            )
            answer = (
                f"Found **{len(rollback_flags)} rollback / blast-radius gap(s)** in {release.name}:\n"
                f"{bullets}\n\nResolving these items will raise the Release Confidence Score above 85 (SHIP)."
            )
        else:
            cited = [rb.id for rb in release.runbooks]
            answer = (
                f"Zero rollback or runbook gaps detected in **{release.name}**. "
                f"All production-impacting issues have verified rollback plans and fresh Confluence runbooks."
            )
        followups = [
            "Can we ship this release right now?",
            "Generate Confluence release notes for this sprint.",
            "Show the Atlassian MCP context trace.",
        ]

    elif chosen_action == "fetch-mcp-context":
        cited = (
            [i.key for i in release.issues]
            + [pr.id for pr in release.pull_requests]
            + [rb.id for rb in release.runbooks]
        )
        trace_lines = "\n".join(
            f"• **{t.source}** via `{t.tool}` → {t.records} record(s) in {t.latency_ms}ms ({t.status})"
            for t in report.mcp_trace
        )
        answer = (
            f"Atlassian MCP Context Bridge hydrated **{release.name}** across 3 live sources:\n"
            f"{trace_lines}"
        )
        followups = [
            "Why is the Release Confidence Score at this level?",
            "Which PR has the highest blast radius?",
            "Generate Confluence release notes.",
        ]

    else:
        # Default: analyze-release-risk
        if any(k in q for k in ("pr", "blast", "diff", "largest", "biggest")) and release.pull_requests:
            biggest = max(
                release.pull_requests,
                key=lambda p: (len(p.services_touched), p.lines_changed, p.files_changed),
            )
            cited = [biggest.id] + ([biggest.linked_issue_key] if biggest.linked_issue_key else [])
            answer = (
                f"Highest blast-radius PR is **{biggest.id}** (`{biggest.title}`): "
                f"**{biggest.files_changed} files**, **{biggest.lines_changed} LOC** across "
                f"**{', '.join(biggest.services_touched)}**. "
                f"Senior review approved: **{'Yes' if biggest.senior_reviewer_approved else 'No'}**; "
                f"Feature flag guard: **{'Yes' if biggest.behind_feature_flag else 'No'}**."
            )
        else:
            cited = list(dict.fromkeys(f.entity_id for f in report.flags[:4]))
            if not cited and release.issues:
                cited = [release.issues[0].key]
            pillar_summary = ", ".join(
                f"{p.label} {p.score}/{p.max_score}" for p in report.breakdown
            )
            if report.flags:
                top_risks = "; ".join(f"{f.title} ({f.entity_id})" for f in report.flags[:3])
                answer = (
                    f"**{release.name}** scores **{report.score}/100 ({report.grade})**. {report.verdict}\n\n"
                    f"**Pillars:** {pillar_summary}.\n"
                    f"**Top blockers:** {top_risks}."
                )
            else:
                answer = (
                    f"**{release.name}** scores **{report.score}/100 ({report.grade})** — ready to ship! "
                    f"All four pillars are green ({pillar_summary}) with zero open risk flags."
                )
        followups = [
            "Which rollback plans or runbooks are missing?",
            "Which PR has the biggest blast radius?",
            "Generate Confluence release notes.",
        ]

    return RovoAskResponse(
        action_invoked=chosen_action,
        answer=answer,
        cited_entities=cited,
        suggested_followups=followups,
        confidence_snapshot={"score": report.score, "grade": report.grade},
    )
