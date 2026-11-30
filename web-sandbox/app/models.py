from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field


class JiraIssue(BaseModel):
    key: str
    summary: str
    issue_type: Literal["Story", "Bug", "Task", "Epic"] = "Story"
    priority: Literal["P0", "P1", "P2", "P3"] = "P2"
    status: Literal["Done", "In Review", "In Progress", "Blocked"] = "Done"
    assignee: str
    qa_signed_off: bool = True
    requires_rollback_plan: bool = False
    has_rollback_plan: bool = True
    linked_pr_id: str | None = None
    linked_runbook_id: str | None = None


class PullRequest(BaseModel):
    id: str
    title: str
    repo: str
    author: str
    files_changed: int = Field(ge=0)
    lines_changed: int = Field(ge=0)
    services_touched: list[str] = Field(default_factory=list)
    senior_reviewer_approved: bool = True
    ci_status: Literal["passed", "failed", "running"] = "passed"
    behind_feature_flag: bool = True
    linked_issue_key: str | None = None


class ConfluenceRunbook(BaseModel):
    id: str
    title: str
    space_key: str = "ENG"
    owner: str
    days_since_updated: int = Field(ge=0)
    rollback_drill_tested: bool = True


class ReleaseScenario(BaseModel):
    id: str
    name: str
    version: str
    sprint_name: str
    target_window: str
    owner_team: str
    summary: str
    issues: list[JiraIssue]
    pull_requests: list[PullRequest]
    runbooks: list[ConfluenceRunbook]


class PillarScore(BaseModel):
    key: str
    label: str
    score: int
    max_score: int
    status: Literal["strong", "warn", "critical"]


class RiskFlag(BaseModel):
    id: str
    entity_id: str
    entity_type: Literal["jira_issue", "pull_request", "runbook"]
    severity: Literal["critical", "high", "medium", "low"]
    category: Literal["sprint_readiness", "pr_blast_radius", "rollback_coverage", "ci_signal"]
    title: str
    detail: str
    remediation: str
    action_key: str | None = None


class McpTraceEvent(BaseModel):
    source: str
    tool: str
    latency_ms: int
    records: int
    status: Literal["ok", "degraded"] = "ok"


class ReleaseConfidenceReport(BaseModel):
    release_id: str
    score: int = Field(ge=0, le=100)
    grade: Literal["SHIP", "CAUTION", "HOLD"]
    verdict: str
    breakdown: list[PillarScore]
    flags: list[RiskFlag]
    mcp_trace: list[McpTraceEvent]


class RemediationRequest(BaseModel):
    action_key: str
    entity_id: str


class RovoAskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=600)
    action: Literal[
        "auto",
        "analyze-release-risk",
        "flag-rollback-gaps",
        "generate-release-notes",
        "fetch-mcp-context",
    ] = "auto"


class RovoAskResponse(BaseModel):
    agent_name: str = "ReleasePulse Advisor (Rovo)"
    action_invoked: str
    answer: str
    cited_entities: list[str]
    suggested_followups: list[str]
    confidence_snapshot: dict


class ReleaseNotesRequest(BaseModel):
    space_key: str = "ENG"
    include_risk_checklist: bool = True


class ReleaseNotesResponse(BaseModel):
    release_id: str
    space_key: str
    title: str
    score: int
    grade: str
    markdown: str
    confluence_storage_html: str
