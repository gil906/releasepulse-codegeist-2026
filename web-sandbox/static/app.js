const state = {
  releases: [],
  activeId: null,
  currentData: null,
  notesData: null,
  notesMode: "md",
  lastScore: 0,
};

const RING_CIRCUMFERENCE = 2 * Math.PI * 58;

function escapeHtml(str) {
  return String(str)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function gradeClass(grade) {
  if (grade === "SHIP") return "pill-ship";
  if (grade === "CAUTION") return "pill-caution";
  return "pill-hold";
}

function gradeColor(grade) {
  if (grade === "SHIP") return "var(--green)";
  if (grade === "CAUTION") return "var(--amber)";
  return "var(--red)";
}

function pillTypeClass(entityId) {
  if (entityId.startsWith("PR-")) return "pill-pr";
  if (entityId.startsWith("RB-")) return "pill-runbook";
  return "pill-jira";
}

function setHighlight(entityId) {
  document.querySelectorAll("[data-entity]").forEach((el) => {
    const match = entityId && el.getAttribute("data-entity") === entityId;
    el.classList.toggle("highlighted", Boolean(match));
  });
}

function bindCrossHighlight(root = document) {
  root.querySelectorAll("[data-entity]").forEach((el) => {
    el.addEventListener("mouseenter", () => setHighlight(el.getAttribute("data-entity")));
    el.addEventListener("mouseleave", () => setHighlight(null));
  });
}

function animateNumber(el, from, to, duration = 450) {
  const start = performance.now();
  function frame(now) {
    const t = Math.min(1, (now - start) / duration);
    const eased = 1 - Math.pow(1 - t, 3);
    el.textContent = String(Math.round(from + (to - from) * eased));
    if (t < 1) requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
}

async function fetchReleases() {
  const res = await fetch("/api/releases");
  state.releases = await res.json();
  renderReleaseTabs();
  if (!state.activeId && state.releases.length > 0) {
    await selectRelease(state.releases[0].id);
  }
}

function renderReleaseTabs() {
  const container = document.getElementById("release-tabs");
  container.innerHTML = state.releases
    .map(
      (r) => `
      <button
        type="button"
        role="tab"
        aria-selected="${r.id === state.activeId}"
        class="release-tab ${r.id === state.activeId ? "active" : ""}"
        data-id="${escapeHtml(r.id)}"
      >
        <span>${escapeHtml(r.name)}</span>
        <span class="tab-score ${gradeClass(r.grade)}">${r.score}</span>
      </button>`
    )
    .join("");

  container.querySelectorAll(".release-tab").forEach((btn) => {
    btn.addEventListener("click", () => selectRelease(btn.dataset.id));
  });
}

async function selectRelease(releaseId) {
  state.activeId = releaseId;
  const res = await fetch(`/api/releases/${encodeURIComponent(releaseId)}`);
  state.currentData = await res.json();
  renderAll();
  renderReleaseTabs();
}

function renderAll() {
  const { release, report } = state.currentData;

  // Update top hero confidence pill
  const heroPill = document.getElementById("hero-confidence-pill");
  heroPill.className = `status-pill ${gradeClass(report.grade)}`;
  heroPill.textContent = `${report.score}/100 · ${report.grade}`;

  // Ring & ticker
  const ring = document.getElementById("score-ring-fill");
  const offset = RING_CIRCUMFERENCE * (1 - report.score / 100);
  ring.style.strokeDashoffset = String(offset);
  ring.style.stroke = gradeColor(report.grade);

  const scoreEl = document.getElementById("score-number");
  animateNumber(scoreEl, state.lastScore, report.score);
  state.lastScore = report.score;

  const gradeEl = document.getElementById("score-grade");
  gradeEl.textContent = report.grade;
  gradeEl.style.color = gradeColor(report.grade);

  document.getElementById("release-sprint-label").textContent = `${release.sprint_name} · ${release.version}`;
  document.getElementById("release-title").textContent = release.name;
  document.getElementById("release-verdict").textContent = report.verdict;
  document.getElementById("release-team").textContent = `Team: ${release.owner_team}`;
  document.getElementById("release-window").textContent = `Window: ${release.target_window}`;

  // Pillars
  document.getElementById("pillar-list").innerHTML = report.breakdown
    .map((p) => {
      const pct = Math.round((p.score / p.max_score) * 100);
      return `
        <div class="pillar-item">
          <div class="pillar-head">
            <span>${escapeHtml(p.label)}</span>
            <span>${p.score}/${p.max_score}</span>
          </div>
          <div class="pillar-bar">
            <span class="bar-${p.status}" style="width:${pct}%"></span>
          </div>
        </div>`;
    })
    .join("");

  // Jira Issues
  document.getElementById("jira-list").innerHTML = release.issues
    .map(
      (i) => `
      <div class="entity-row" data-entity="${escapeHtml(i.key)}">
        <div class="entity-main">
          <div class="entity-title">${escapeHtml(i.summary)}</div>
          <div class="entity-sub">
            ${escapeHtml(i.priority)} · ${escapeHtml(i.status)} · QA: ${i.qa_signed_off ? "Signed off" : "Pending"}
            ${i.requires_rollback_plan ? ` · Rollback: ${i.has_rollback_plan ? "Verified" : "Missing"}` : ""}
          </div>
        </div>
        <span class="entity-pill pill-jira" data-entity="${escapeHtml(i.key)}">${escapeHtml(i.key)}</span>
      </div>`
    )
    .join("");

  // Pull Requests
  document.getElementById("pr-list").innerHTML = release.pull_requests
    .map(
      (pr) => `
      <div class="entity-row" data-entity="${escapeHtml(pr.id)}">
        <div class="entity-main">
          <div class="entity-title">${escapeHtml(pr.title)}</div>
          <div class="entity-sub">
            ${pr.files_changed} files · ${pr.lines_changed} LOC · ${pr.services_touched.length} service(s) ·
            Senior review: ${pr.senior_reviewer_approved ? "Approved" : "Missing"}
          </div>
        </div>
        <span class="entity-pill pill-pr" data-entity="${escapeHtml(pr.id)}">${escapeHtml(pr.id)}</span>
      </div>`
    )
    .join("");

  // Confluence Runbooks
  document.getElementById("runbook-list").innerHTML = release.runbooks
    .map(
      (rb) => `
      <div class="entity-row" data-entity="${escapeHtml(rb.id)}">
        <div class="entity-main">
          <div class="entity-title">${escapeHtml(rb.title)}</div>
          <div class="entity-sub">
            Space ${escapeHtml(rb.space_key)} · Updated ${rb.days_since_updated}d ago ·
            Drill: ${rb.rollback_drill_tested ? "Tested" : "Untested"}
          </div>
        </div>
        <span class="entity-pill pill-runbook" data-entity="${escapeHtml(rb.id)}">${escapeHtml(rb.id)}</span>
      </div>`
    )
    .join("");

  // Risk Flags
  document.getElementById("flag-count-badge").textContent = `${report.flags.length} open`;
  const flagsEl = document.getElementById("flags-list");
  if (report.flags.length === 0) {
    flagsEl.innerHTML = `<div class="empty-state">All release gates passed — zero open risk flags. Ready to ship!</div>`;
  } else {
    flagsEl.innerHTML = report.flags
      .map(
        (f) => `
        <div class="flag-card" data-entity="${escapeHtml(f.entity_id)}">
          <div class="flag-top">
            <span class="sev-badge sev-${escapeHtml(f.severity)}">${escapeHtml(f.severity)}</span>
            <span class="entity-pill ${pillTypeClass(f.entity_id)}" data-entity="${escapeHtml(f.entity_id)}">
              ${escapeHtml(f.entity_id)}
            </span>
          </div>
          <strong>${escapeHtml(f.title)}</strong>
          <p class="flag-detail">${escapeHtml(f.detail)}</p>
          <div class="flag-footer">
            <span class="muted">${escapeHtml(f.remediation)}</span>
            ${
              f.action_key
                ? `<button type="button" class="fix-btn" data-action="${escapeHtml(f.action_key)}" data-entity-id="${escapeHtml(f.entity_id)}">Fix Gap</button>`
                : ""
            }
          </div>
        </div>`
      )
      .join("");

    flagsEl.querySelectorAll(".fix-btn").forEach((btn) => {
      btn.addEventListener("click", () => applyFix(btn.dataset.action, btn.dataset.entityId));
    });
  }

  // Inspector MCP Trace
  document.getElementById("mcp-trace-list").innerHTML = report.mcp_trace
    .map(
      (t) => `
      <div class="trace-row">
        <strong>${escapeHtml(t.source)}</strong><br/>
        <code>${escapeHtml(t.tool)}</code> · ${t.records} record(s) · ${t.latency_ms}ms · ${escapeHtml(t.status)}
      </div>`
    )
    .join("");

  // Keep release tab score synced
  const tabObj = state.releases.find((r) => r.id === release.id);
  if (tabObj) {
    tabObj.score = report.score;
    tabObj.grade = report.grade;
    renderReleaseTabs();
  }

  bindCrossHighlight();
}

async function applyFix(actionKey, entityId) {
  const res = await fetch(`/api/releases/${encodeURIComponent(state.activeId)}/remediate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ action_key: actionKey, entity_id: entityId }),
  });
  if (!res.ok) return;
  const data = await res.json();
  state.currentData = { release: data.release, report: data.report };
  renderAll();
}

async function resetScenario() {
  if (!state.activeId) return;
  const res = await fetch(`/api/releases/${encodeURIComponent(state.activeId)}/reset`, { method: "POST" });
  if (!res.ok) return;
  const data = await res.json();
  state.currentData = { release: data.release, report: data.report };
  renderAll();
}

async function askRovo(question) {
  if (!state.activeId || !question.trim()) return;
  const box = document.getElementById("rovo-response");
  const badge = document.getElementById("rovo-action-badge");
  badge.textContent = "Invoking…";
  box.textContent = "Querying ReleasePulse Advisor…";

  const res = await fetch(`/api/releases/${encodeURIComponent(state.activeId)}/rovo/ask`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });
  const data = await res.json();
  badge.textContent = data.action_invoked;

  const pillsHtml = (data.cited_entities || [])
    .map(
      (id) =>
        `<span class="entity-pill ${pillTypeClass(id)}" data-entity="${escapeHtml(id)}">${escapeHtml(id)}</span>`
    )
    .join("");

  box.innerHTML = `<div>${escapeHtml(data.answer).replaceAll("**", "")}</div>${
    pillsHtml ? `<div class="rovo-citations"><span class="muted">Cited:</span>${pillsHtml}</div>` : ""
  }`;
  bindCrossHighlight(box);
}

async function openReleaseNotesModal() {
  if (!state.activeId) return;
  const res = await fetch(`/api/releases/${encodeURIComponent(state.activeId)}/release-notes`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ space_key: "ENG", include_risk_checklist: true }),
  });
  state.notesData = await res.json();
  document.getElementById("notes-modal-title").textContent = state.notesData.title;
  renderNotesOutput();
  document.getElementById("notes-modal").classList.remove("hidden");
}

function renderNotesOutput() {
  if (!state.notesData) return;
  const out = document.getElementById("notes-output");
  out.textContent =
    state.notesMode === "md" ? state.notesData.markdown : state.notesData.confluence_storage_html;
  document.getElementById("tab-md").classList.toggle("active", state.notesMode === "md");
  document.getElementById("tab-html").classList.toggle("active", state.notesMode === "html");
}

async function loadManifestSummary() {
  const res = await fetch("/api/inspector/forge-manifest");
  if (!res.ok) return;
  const m = await res.json();
  document.getElementById("manifest-summary").innerHTML = `
    <div class="trace-row"><strong>Runtime:</strong> ${escapeHtml(m.runtime)}<br/><strong>App ID:</strong> <code>${escapeHtml(m.app_id)}</code></div>
    <div class="trace-row"><strong>Jira Modules:</strong> ${escapeHtml([...m.modules.jira_issue_panels, ...m.modules.jira_dashboard_gadgets].join(", "))}</div>
    <div class="trace-row"><strong>Rovo Agent:</strong> ${escapeHtml(m.modules.rovo_agents.join(", "))}</div>
    <div class="trace-row"><strong>Rovo Actions:</strong> ${m.modules.rovo_actions.map((a) => `<code>${escapeHtml(a.key)}</code>`).join(" · ")}</div>
    <div class="trace-row"><strong>Scopes:</strong> ${m.scopes.map((s) => `<code>${escapeHtml(s)}</code>`).join(" ")}</div>
  `;
}

function initUI() {
  // Theme toggle
  document.getElementById("theme-toggle").addEventListener("click", () => {
    const html = document.documentElement;
    html.setAttribute("data-theme", html.getAttribute("data-theme") === "dark" ? "light" : "dark");
  });

  // Onboarding collapsible toggle
  const toggleBtn = document.getElementById("onboarding-toggle");
  const steps = document.getElementById("onboarding-steps");
  toggleBtn.addEventListener("click", () => {
    const hidden = steps.classList.toggle("hidden");
    toggleBtn.textContent = hidden ? "Show guide" : "Hide guide";
    toggleBtn.setAttribute("aria-expanded", String(!hidden));
  });

  // Inspector drawer
  const drawer = document.getElementById("inspector-drawer");
  const backdrop = document.getElementById("drawer-backdrop");
  const closeDrawer = () => {
    drawer.classList.add("hidden");
    backdrop.classList.add("hidden");
  };
  document.getElementById("inspector-open-btn").addEventListener("click", () => {
    drawer.classList.remove("hidden");
    backdrop.classList.remove("hidden");
  });
  document.getElementById("inspector-close-btn").addEventListener("click", closeDrawer);
  backdrop.addEventListener("click", closeDrawer);

  // Scenario controls
  document.getElementById("reset-scenario-btn").addEventListener("click", resetScenario);
  document.getElementById("open-notes-btn").addEventListener("click", openReleaseNotesModal);

  // Notes modal
  document.getElementById("notes-close-btn").addEventListener("click", () => {
    document.getElementById("notes-modal").classList.add("hidden");
  });
  document.getElementById("tab-md").addEventListener("click", () => {
    state.notesMode = "md";
    renderNotesOutput();
  });
  document.getElementById("tab-html").addEventListener("click", () => {
    state.notesMode = "html";
    renderNotesOutput();
  });
  document.getElementById("copy-notes-btn").addEventListener("click", async () => {
    const text = document.getElementById("notes-output").textContent;
    if (navigator.clipboard) {
      await navigator.clipboard.writeText(text);
    }
    const btn = document.getElementById("copy-notes-btn");
    btn.textContent = "Copied!";
    setTimeout(() => {
      btn.textContent = "Copy to Clipboard";
    }, 1500);
  });

  // Rovo Q&A
  document.getElementById("rovo-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const input = document.getElementById("rovo-input");
    const q = input.value.trim();
    if (q) {
      askRovo(q);
      input.value = "";
    }
  });
  document.querySelectorAll(".prompt-chip").forEach((chip) => {
    chip.addEventListener("click", () => askRovo(chip.dataset.q));
  });

  fetchReleases();
  loadManifestSummary();
}

document.addEventListener("DOMContentLoaded", initUI);
