"use strict";

/**
 * Deterministic Release Confidence Score (0-100) engine shared with the Forge runtime.
 * Mirrors web-sandbox/app/scoring.py so Jira Cloud and Judge Sandbox produce identical scores.
 */
function computeReleaseConfidence(release) {
  const issues = release.issues || [];
  const prs = release.pull_requests || [];
  const runbooks = release.runbooks || [];
  const flags = [];

  // 1. Sprint Readiness (25 pts)
  let sprintScore = 25;
  const unresolvedBlockers = issues.filter(
    (i) => i.priority === "P0" || (i.priority === "P1" && i.status !== "Done")
  );
  for (const issue of unresolvedBlockers) {
    sprintScore -= 8;
    flags.push({
      id: `flag-blocker-${issue.key}`,
      entity_id: issue.key,
      entity_type: "jira_issue",
      severity: "high",
      category: "sprint_readiness",
      title: `Unresolved ${issue.priority} issue: ${issue.key}`,
      detail: `${issue.summary} is still in "${issue.status}" without QA sign-off.`,
      remediation: "Resolve blocker or move issue out of the release cut."
    });
  }
  const qaPending = issues.filter((i) => !i.qa_signed_off);
  if (issues.length > 0 && qaPending.length > 0) {
    const penalty = Math.min(9, Math.round((qaPending.length / issues.length) * 10));
    sprintScore -= penalty;
  }
  sprintScore = Math.max(0, sprintScore);

  // 2. PR Blast Radius (30 pts)
  let blastScore = 30;
  for (const pr of prs) {
    const isHighBlast =
      pr.files_changed >= 25 ||
      pr.lines_changed >= 1000 ||
      (pr.services_touched || []).length >= 3;
    if (isHighBlast) {
      blastScore -= 12;
      flags.push({
        id: `flag-blast-${pr.id}`,
        entity_id: pr.id,
        entity_type: "pull_request",
        severity: "high",
        category: "pr_blast_radius",
        title: `High blast-radius PR: ${pr.id}`,
        detail: `${pr.files_changed} files, ${pr.lines_changed} LOC across ${(pr.services_touched || []).join(", ")}.`,
        remediation: "Split PR or require senior reviewer + feature-flag guard."
      });
    }
    if (!pr.senior_reviewer_approved) {
      blastScore -= 6;
      flags.push({
        id: `flag-review-${pr.id}`,
        entity_id: pr.id,
        entity_type: "pull_request",
        severity: "medium",
        category: "pr_blast_radius",
        title: `Missing senior approval on ${pr.id}`,
        detail: `"${pr.title}" touches production code without senior reviewer sign-off.`,
        remediation: "Assign a Staff/Principal code owner to review before merge."
      });
    }
  }
  blastScore = Math.max(0, blastScore);

  // 3. Rollback & Runbook Coverage (25 pts)
  let rollbackScore = 25;
  const missingRollback = issues.filter((i) => i.requires_rollback_plan && !i.has_rollback_plan);
  for (const issue of missingRollback) {
    rollbackScore -= 12;
    flags.push({
      id: `flag-rollback-${issue.key}`,
      entity_id: issue.key,
      entity_type: "jira_issue",
      severity: "critical",
      category: "rollback_coverage",
      title: `Missing rollback plan on ${issue.key}`,
      detail: `Production-impacting change "${issue.summary}" has no documented rollback procedure.`,
      remediation: "Attach a verified rollback step and DB downgrade script."
    });
  }
  for (const rb of runbooks) {
    if (rb.days_since_updated > 60) {
      rollbackScore -= 7;
      flags.push({
        id: `flag-runbook-${rb.id}`,
        entity_id: rb.id,
        entity_type: "runbook",
        severity: "medium",
        category: "rollback_coverage",
        title: `Stale Confluence runbook: ${rb.id}`,
        detail: `"${rb.title}" was last updated ${rb.days_since_updated} days ago (threshold: 60 days).`,
        remediation: "Verify on-call steps in Confluence and stamp fresh review date."
      });
    }
  }
  rollbackScore = Math.max(0, rollbackScore);

  // 4. Test & CI Signal (20 pts)
  let ciScore = 20;
  const failingPrs = prs.filter((p) => p.ci_status !== "passed");
  for (const pr of failingPrs) {
    ciScore -= 10;
    flags.push({
      id: `flag-ci-${pr.id}`,
      entity_id: pr.id,
      entity_type: "pull_request",
      severity: "high",
      category: "ci_signal",
      title: `CI checks not green on ${pr.id}`,
      detail: `Pipeline status is "${pr.ci_status}" for "${pr.title}".`,
      remediation: "Fix failing integration tests before cutting the release."
    });
  }
  const unguardedHighRisk = prs.filter(
    (p) => (p.files_changed >= 25 || p.lines_changed >= 1000) && !p.behind_feature_flag
  );
  if (unguardedHighRisk.length > 0) {
    ciScore -= 5;
  }
  ciScore = Math.max(0, ciScore);

  const score = Math.max(0, Math.min(100, sprintScore + blastScore + rollbackScore + ciScore));
  const grade = score >= 85 ? "SHIP" : score >= 65 ? "CAUTION" : "HOLD";

  return {
    score,
    grade,
    breakdown: [
      { key: "sprint_readiness", label: "Sprint Readiness", score: sprintScore, max_score: 25 },
      { key: "pr_blast_radius", label: "PR Blast Radius", score: blastScore, max_score: 30 },
      { key: "rollback_coverage", label: "Rollback & Runbooks", score: rollbackScore, max_score: 25 },
      { key: "ci_signal", label: "CI & Canary Signal", score: ciScore, max_score: 20 }
    ],
    flags
  };
}

module.exports = { computeReleaseConfidence };
