from __future__ import annotations

from html import escape
from .models import ReleaseConfidenceReport, ReleaseNotesResponse, ReleaseScenario


def build_confluence_release_notes(
    release: ReleaseScenario,
    report: ReleaseConfidenceReport,
    space_key: str = "ENG",
    include_risk_checklist: bool = True,
) -> ReleaseNotesResponse:
    title = f"Release Notes — {release.name} ({release.version})"

    issue_lines = [
        f"- **{i.key}** [{i.issue_type} · {i.priority}] {i.summary} — *{i.status}* (Owner: {i.assignee})"
        for i in release.issues
    ]
    pr_lines = [
        f"- **{pr.id}** `{pr.repo}` — {pr.title} ({pr.files_changed} files, {pr.lines_changed} LOC, "
        f"Flagged: {'Yes' if pr.behind_feature_flag else 'No'})"
        for pr in release.pull_requests
    ]
    runbook_lines = [
        f"- **{rb.id}** ({rb.space_key}) — {rb.title} (Updated {rb.days_since_updated}d ago, "
        f"Drill tested: {'Yes' if rb.rollback_drill_tested else 'No'})"
        for rb in release.runbooks
    ]

    sections = [
        f"# {title}",
        f"**Sprint:** {release.sprint_name} | **Team:** {release.owner_team} | **Window:** {release.target_window}",
        f"**Release Confidence Score:** `{report.score}/100 ({report.grade})` — {report.verdict}",
        "## Executive Summary",
        release.summary,
        "## Included Jira Issues",
        "\n".join(issue_lines) or "- No Jira issues linked.",
        "## Linked Pull Requests & Blast Radius",
        "\n".join(pr_lines) or "- No pull requests linked.",
        "## Confluence Runbooks",
        "\n".join(runbook_lines) or "- No runbooks linked.",
    ]

    if include_risk_checklist:
        if report.flags:
            flag_lines = [
                f"- [ ] **[{f.severity.upper()}] {f.title}** ({f.entity_id}) — {f.remediation}"
                for f in report.flags
            ]
        else:
            flag_lines = ["- [x] All release gates green — zero open rollback or blast-radius flags."]
        sections.append("## Pre-Ship Risk & Rollback Checklist")
        sections.append("\n".join(flag_lines))

    markdown = "\n\n".join(sections)

    badge_color = {"SHIP": "Green", "CAUTION": "Yellow", "HOLD": "Red"}.get(report.grade, "Grey")
    html_issues = "".join(
        f"<li><strong>{escape(i.key)}</strong> ({escape(i.priority)}, {escape(i.status)}): "
        f"{escape(i.summary)}</li>"
        for i in release.issues
    )
    html_flags = "".join(
        f"<li><strong>[{escape(f.severity.upper())}]</strong> {escape(f.title)} — {escape(f.remediation)}</li>"
        for f in report.flags
    ) or "<li>All release gates passed with zero open risk flags.</li>"

    confluence_storage_html = (
        f"<h1>{escape(title)}</h1>"
        f'<p><ac:structured-macro ac:name="status">'
        f'<ac:parameter ac:name="colour">{badge_color}</ac:parameter>'
        f'<ac:parameter ac:name="title">Confidence {report.score}/100 · {report.grade}</ac:parameter>'
        f"</ac:structured-macro></p>"
        f"<p>{escape(release.summary)}</p>"
        f"<h2>Included Jira Issues</h2><ul>{html_issues}</ul>"
        f"<h2>Pre-Ship Risk &amp; Rollback Checklist</h2><ul>{html_flags}</ul>"
    )

    return ReleaseNotesResponse(
        release_id=release.id,
        space_key=space_key,
        title=title,
        score=report.score,
        grade=report.grade,
        markdown=markdown,
        confluence_storage_html=confluence_storage_html,
    )
