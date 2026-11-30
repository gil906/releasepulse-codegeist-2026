"use strict";

const { computeReleaseConfidence } = require("./scoring");
const { fetchMcpReleaseContext } = require("./mcp-bridge");

let Resolver;
let api;
let route;
try {
  Resolver = require("@forge/resolver").default;
  const forgeApi = require("@forge/api");
  api = forgeApi.default;
  route = forgeApi.route;
} catch (_err) {
  // Allows local static syntax validation & tests without Forge runtime installed.
  Resolver = class FallbackResolver {
    constructor() {
      this.defs = {};
    }
    define(name, fn) {
      this.defs[name] = fn;
    }
    getDefinitions() {
      return this.defs;
    }
  };
}

const resolver = new Resolver();

resolver.define("getIssueConfidence", async ({ context }) => {
  const issueKey = context?.extension?.issue?.key || "PAY-412";
  const sprintId = context?.extension?.sprint?.id || "release-2.14-payments";
  const release = await fetchMcpReleaseContext(sprintId, { api, route });
  const report = computeReleaseConfidence(release);
  const issueFlags = report.flags.filter((f) => f.entity_id === issueKey);
  return {
    issueKey,
    sprintId,
    ...report,
    issueFlags
  };
});

resolver.define("getSprintConfidence", async ({ payload }) => {
  const sprintId = payload?.sprintId || "release-2.14-payments";
  const release = await fetchMcpReleaseContext(sprintId, { api, route });
  const report = computeReleaseConfidence(release);
  return { sprintId, release, report };
});

async function analyzeReleaseRisk(payload) {
  const sprintId = payload?.sprintId || "release-2.14-payments";
  const release = await fetchMcpReleaseContext(sprintId, { api, route });
  const report = computeReleaseConfidence(release);
  return {
    sprintId,
    score: report.score,
    grade: report.grade,
    breakdown: report.breakdown,
    flagCount: report.flags.length,
    summary: `ReleasePulse Confidence Score for ${sprintId} is ${report.score}/100 (${report.grade}) with ${report.flags.length} active risk flags.`
  };
}

async function flagRollbackGaps(payload) {
  const sprintId = payload?.sprintId || "release-2.14-payments";
  const release = await fetchMcpReleaseContext(sprintId, { api, route });
  const report = computeReleaseConfidence(release);
  const rollbackFlags = report.flags.filter(
    (f) => f.category === "rollback_coverage" || f.category === "pr_blast_radius"
  );
  return {
    sprintId,
    gaps: rollbackFlags,
    count: rollbackFlags.length
  };
}

async function generateReleaseNotes(payload) {
  const sprintId = payload?.sprintId || "release-2.14-payments";
  const spaceKey = payload?.spaceKey || "ENG";
  const release = await fetchMcpReleaseContext(sprintId, { api, route });
  const report = computeReleaseConfidence(release);

  const issueLines = release.issues
    .map((i) => `- **${i.key}**: ${i.summary} (${i.status})`)
    .join("\n");
  const flagLines = report.flags.length
    ? report.flags.map((f) => `- [${f.severity.toUpperCase()}] ${f.title} — ${f.remediation}`).join("\n")
    : "- All release gates passed with zero open risk flags.";

  const markdown = [
    `# Release Notes: ${sprintId}`,
    `**Release Confidence Score:** ${report.score}/100 (${report.grade})`,
    `## Included Jira Issues`,
    issueLines,
    `## Rollback & Risk Checklist`,
    flagLines
  ].join("\n\n");

  return {
    sprintId,
    spaceKey,
    title: `Release Notes — ${sprintId}`,
    score: report.score,
    grade: report.grade,
    markdown
  };
}

async function fetchMcpContext(payload) {
  const sprintId = payload?.sprintId || "release-2.14-payments";
  return fetchMcpReleaseContext(sprintId, { api, route });
}

exports.handler = resolver.getDefinitions();
exports.analyzeReleaseRisk = analyzeReleaseRisk;
exports.flagRollbackGaps = flagRollbackGaps;
exports.generateReleaseNotes = generateReleaseNotes;
exports.fetchMcpContext = fetchMcpContext;
