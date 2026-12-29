const ASSET = "assets/platform-intelligence/";

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

async function loadJson(name) {
  const response = await fetch(ASSET + name);
  if (!response.ok) throw new Error(name + " could not be loaded");
  return response.json();
}

function jsonBlock(value, label) {
  const text = JSON.stringify(value, null, 2);
  return `<div class="toolbar"><button type="button" data-copy="${escapeHtml(text)}">Copy ${escapeHtml(label)}</button></div><details><summary>Show ${escapeHtml(label)}</summary><pre>${escapeHtml(text)}</pre></details>`;
}

const architecture = {
  catalog: {title:"Authoritative source catalog", status:"Implemented and locally validated", purpose:"Centralizes acquisition contracts, prerequisites, dependencies, and extraction configuration.", inputs:"Catalog version source-catalog-2 and demonstration profiles.", outputs:"Eligible sources, strategies, and limitations.", decision:"Acquisition rules stay in the catalog instead of tenant-specific code.", code:"projects/platform-intelligence/config/contracts/source-catalog-2.json"},
  planner: {title:"Ingestion planner", status:"Implemented and locally validated", purpose:"Selects sources, resolves dependencies, and marks tasks that must wait for discovery.", inputs:"Profile, mode, and catalog.", outputs:"A plan whose dependent resources are pending until parent APIs return identifiers.", decision:"The engine discovers identifiers from API responses. It does not read the fictional tenant-state file.", code:"projects/platform-intelligence/src/platform_intelligence/ingest.py"},
  discovery: {title:"Tenant discovery and task generation", status:"Implemented and locally validated", purpose:"Turns discovered workspaces, users, groups, datasets, and reports into extraction tasks.", inputs:"Parent API inventories.", outputs:"Fan-out tasks keyed by discovered resource identifiers.", decision:"Dependent work is generated only after the parent inventory is usable.", code:"projects/platform-intelligence/docs/engineering/tenant-discovery-and-fanout.md"},
  strategies: {title:"Extraction strategies", status:"Implemented and locally validated", purpose:"Handles snapshots, pagination, UTC activity windows, modified discovery, and asynchronous scanner jobs.", inputs:"Source strategy and request window.", outputs:"Committed response pages and completeness status.", decision:"Asynchronous and paginated work is resumable.", code:"projects/platform-intelligence/docs/engineering/ingestion-engine-architecture.md"},
  resilience: {title:"Retry, rate limiting, concurrency, and checkpoints", status:"Implemented and locally validated", purpose:"Controls request pace, retries transient failures, isolates source failures, and advances checkpoints only after durable commit.", inputs:"Rate-limit policy, retry policy, and execution state.", outputs:"Checkpoints, completeness records, and recoverable run state.", decision:"Recovery uses persisted state. A non-idempotent scanner submission is not blindly repeated.", code:"projects/platform-intelligence/docs/engineering/checkpoint-and-recovery-architecture.md"},
  client: {title:"Shared API client", status:"Implemented and locally validated", purpose:"Prepares requests, applies authentication, and records sanitized request metadata.", inputs:"Source contract and provider interfaces.", outputs:"API responses for the ingestion engine.", decision:"Extraction logic stays independent of the communication environment.", code:"projects/platform-intelligence/src/platform_intelligence/client.py"},
  demo: {title:"Demonstration environment", status:"Implemented and locally validated", purpose:"Uses simulated authentication, an in-process API simulator, and fictional tenant state.", inputs:"Deterministic tenant seed and simulation time.", outputs:"Contract-shaped responses without a Microsoft tenant.", decision:"The simulator generates responses from tenant state rather than replaying one fixed file for every request.", code:"projects/platform-intelligence/src/platform_intelligence/endpoint_simulator.py"},
  enterprise: {title:"Enterprise communication path", status:"Mock validated", purpose:"Uses service-principal authentication and HTTP transport toward Microsoft API hosts.", inputs:"Azure Identity credential and HTTP client.", outputs:"HTTP responses. Live Microsoft integration has not been performed.", decision:"Environment-specific communication is isolated behind provider interfaces.", code:"projects/platform-intelligence/src/platform_intelligence/http_transport.py"},
  bronze: {title:"Bronze evidence and completeness", status:"Implemented and locally validated", purpose:"Stores acquired payloads, execution state, and completeness. The current Bronze layout is used by ingestion and will be enhanced later.", inputs:"Committed API and supplementary evidence.", outputs:"Payloads, manifests, checkpoints, and completeness status.", decision:"Missing or unauthorized evidence is not recorded as a successful empty inventory.", code:"projects/platform-intelligence/docs/engineering/acquisition-completeness-model.md"},
  analytics: {title:"Historical Silver, Gold, and scoring", status:"Historical baseline only", purpose:"Silver, Gold, and scoring exist for the earlier evidence-4 history. They are not yet fed by the new tenant-state ingestion evidence.", inputs:"Historical evidence-4 Bronze replay.", outputs:"Validated KPI actuals and scores for that historical baseline.", decision:"The new ingestion path is not presented as a completed analytical pipeline.", code:"projects/platform-intelligence/docs/engineering/DE-04-validation-results.md"}
};

const simpleArchitecture = {
  catalog: "Locally validated. The catalog defines how each source is collected.",
  engine: "Locally validated. The engine discovers resources and runs dependent extraction.",
  client: "Locally validated. The shared client sends requests through interchangeable providers.",
  sim: "Locally validated. Demonstrations use simulated authentication and a fictional tenant.",
  enterprise: "Mock validated. Live Microsoft tenant integration has not been performed.",
  evidence: "Locally validated. Evidence and completeness are stored after acquisition."
};

function renderSimpleArchitecture() {
  const mount = document.querySelector("[data-simple-arch]");
  const detail = document.querySelector("[data-simple-detail]");
  function show(id) {
    detail.textContent = simpleArchitecture[id];
    mount.querySelectorAll("button").forEach((button) => button.setAttribute("aria-pressed", button.dataset.node === id ? "true" : "false"));
  }
  mount.addEventListener("click", (event) => {
    const button = event.target.closest("button");
    if (button) show(button.dataset.node);
  });
  show("catalog");
}

function bindDialogs() {
  let opener = null;
  document.addEventListener("click", (event) => {
    const open = event.target.closest("[data-open]");
    if (open) {
      opener = open;
      document.getElementById(open.dataset.open).showModal();
    }
    const close = event.target.closest("[data-close]");
    if (close) close.closest("dialog").close();
  });
  document.querySelectorAll("dialog").forEach((dialog) => {
    dialog.addEventListener("close", () => {
      if (opener) opener.focus();
    });
  });
}

function renderArchitecture() {
  const buttons = document.querySelector("[data-arch-buttons]");
  const detail = document.querySelector("[data-arch-detail]");
  buttons.innerHTML = Object.entries(architecture).map(([id, item], index) =>
    `<button type="button" class="arch-btn" data-arch="${id}" aria-pressed="${index === 0 ? "true" : "false"}">${escapeHtml(item.title)}</button>`
  ).join("");
  function show(id) {
    const item = architecture[id];
    detail.innerHTML = `<p class="status-text">${escapeHtml(item.status)}</p><h3>${escapeHtml(item.title)}</h3><p>${escapeHtml(item.purpose)}</p><p><strong>Inputs.</strong> ${escapeHtml(item.inputs)}</p><p><strong>Outputs.</strong> ${escapeHtml(item.outputs)}</p><p><strong>Decision.</strong> ${escapeHtml(item.decision)}</p><p><a href="https://github.com/niki-os/powerbi-portfolio/blob/main/${escapeHtml(item.code)}">Source or documentation</a></p>`;
    buttons.querySelectorAll("button").forEach((button) => button.setAttribute("aria-pressed", button.dataset.arch === id ? "true" : "false"));
  }
  buttons.addEventListener("click", (event) => {
    const button = event.target.closest("button");
    if (button) show(button.dataset.arch);
  });
  show("catalog");
}

function unique(values) {
  return [...new Set(values.filter(Boolean))].sort();
}

function fillSelect(select, values) {
  select.innerHTML = `<option value="">All</option>` + values.map((value) => `<option value="${escapeHtml(value)}">${escapeHtml(value)}</option>`).join("");
}

function renderCatalog(catalog) {
  const sources = catalog.sources;
  const search = document.querySelector("#catalog-search");
  const filters = {
    family: document.querySelector("#filter-family"),
    domain: document.querySelector("#filter-domain"),
    importance: document.querySelector("#filter-importance"),
    viability: document.querySelector("#filter-viability"),
    status: document.querySelector("#filter-status"),
    lifecycle: document.querySelector("#filter-lifecycle"),
    profile: document.querySelector("#filter-profile"),
    auth: document.querySelector("#filter-auth")
  };
  fillSelect(filters.family, unique(sources.map((item) => item.family)));
  fillSelect(filters.domain, unique(sources.map((item) => item.domain)));
  fillSelect(filters.importance, unique(sources.map((item) => item.business_importance)));
  fillSelect(filters.viability, unique(sources.map((item) => item.acquisition_viability)));
  fillSelect(filters.status, unique(sources.map((item) => item.implementation_status)));
  fillSelect(filters.lifecycle, unique(sources.map((item) => item.lifecycle_status)));
  const list = document.querySelector("[data-catalog-list]");
  const count = document.querySelector("[data-catalog-count]");
  function matches(item) {
    const query = search.value.trim().toLowerCase();
    const haystack = `${item.name} ${item.id} ${item.purpose} ${item.path || ""}`.toLowerCase();
    if (query && !haystack.includes(query)) return false;
    if (filters.family.value && item.family !== filters.family.value) return false;
    if (filters.domain.value && item.domain !== filters.domain.value) return false;
    if (filters.importance.value && item.business_importance !== filters.importance.value) return false;
    if (filters.viability.value && item.acquisition_viability !== filters.viability.value) return false;
    if (filters.status.value && item.implementation_status !== filters.status.value) return false;
    if (filters.lifecycle.value && item.lifecycle_status !== filters.lifecycle.value) return false;
    if (filters.profile.value && !(item.profiles || []).includes(filters.profile.value)) return false;
    if (filters.auth.value === "unattended" && item.unattended_supported !== true) return false;
    if (filters.auth.value === "delegated" && item.delegated_required !== true) return false;
    if (filters.auth.value === "not-unattended" && item.unattended_supported === true) return false;
    return true;
  }
  function draw() {
    const visible = sources.filter(matches);
    count.textContent = `${visible.length} of ${catalog.source_count} source contracts`;
    list.innerHTML = visible.map((item) => {
      const docs = item.documentation_url ? `<p><a href="${escapeHtml(item.documentation_url)}">Microsoft documentation</a></p>` : "<p>No public Microsoft documentation URL is recorded for this source.</p>";
      return `<details class="source"><summary>${escapeHtml(item.name)} <span class="status-text">${escapeHtml(item.implementation_status)}</span></summary>
        <p>${escapeHtml(item.id)} · ${escapeHtml(item.family)} · ${escapeHtml(item.method || "file intake")} ${escapeHtml(item.path || "")}</p>
        <p>${escapeHtml(item.purpose)}</p>
        <p>Pagination: ${escapeHtml(item.pagination || "not applicable")}. Strategy: ${escapeHtml(item.extraction_strategy || "not assigned")}.</p>
        <p>Prerequisites: ${(item.depends_on || []).map(escapeHtml).join(", ") || "None recorded"}.</p>
        <p>Limitation: ${escapeHtml(item.limitations || "None recorded")}.</p>
        ${docs}
      </details>`;
    }).join("");
  }
  [search, ...Object.values(filters)].forEach((control) => control.addEventListener("input", draw));
  draw();
}

function renderSimulator(data) {
  const workspaceMount = document.querySelector("[data-workspaces]");
  workspaceMount.innerHTML = data.workspaces.map((item) =>
    `<label><input type="checkbox" value="${escapeHtml(item.id)}" ${data.scanner.request.body.workspaces.includes(item.id) ? "checked" : ""}> ${escapeHtml(item.name)}</label>`
  ).join("");
  const scannerOut = document.querySelector("[data-scanner-output]");
  let step = 0;
  const steps = [
    () => `<p>Selected workspaces are ready. The recorded submission used the two checked workspaces from the Python run.</p>`,
    () => `<p>Submission returned HTTP ${data.scanner.submission.status_code}.</p>${jsonBlock(data.scanner.request, "scanner request")}${jsonBlock(data.scanner.submission.body, "submission response")}`,
    () => `<p>First poll.</p>${jsonBlock(data.scanner.polls[0], "first poll")}`,
    () => `<p>Second poll.</p>${jsonBlock(data.scanner.polls[1], "second poll")}`,
    () => `<p>Result retrieval returned only the requested workspaces: ${data.scanner.result.returned_workspace_ids.map(escapeHtml).join(", ")}.</p>${jsonBlock(data.scanner.result.body, "scan result")}`
  ];
  document.querySelector("[data-scanner-next]").addEventListener("click", () => {
    scannerOut.innerHTML = steps[Math.min(step, steps.length - 1)]();
    step += 1;
  });
  scannerOut.innerHTML = steps[0]();

  const activity = document.querySelector("[data-activity]");
  let page = 0;
  function showPage() {
    const current = data.activity.pages[page];
    activity.innerHTML = `<p>Window ${escapeHtml(data.activity.window.startDateTime)} to ${escapeHtml(data.activity.window.endDateTime)}. Page ${page + 1} of ${data.activity.page_count}. Events on this page: ${current.event_count}. Continuation: ${current.continuationUri ? "present" : "none, acquisition complete"}.</p>${jsonBlock({event_count: current.event_count, continuationUri: current.continuationUri, lastResultSet_present: current.has_lastResultSet}, "page summary")}`;
  }
  document.querySelector("[data-activity-next]").addEventListener("click", () => {
    page = Math.min(page + 1, data.activity.pages.length - 1);
    showPage();
  });
  showPage();

  const authSelect = document.querySelector("#auth-scenario");
  const authOut = document.querySelector("[data-auth-output]");
  const scenarios = {
    valid: data.authorization.valid,
    wrong_audience: data.authorization.wrong_audience,
    expired_token: data.authorization.expired_token,
    missing_permission: data.authorization.missing_permission,
    restricted: data.authorization.restricted_workspace_items,
    preview_disabled: data.authorization.preview_disabled
  };
  function showAuth() {
    const chosen = scenarios[authSelect.value];
    authOut.innerHTML = `<p class="status-text">Recorded outcome</p>${jsonBlock(chosen, "authorization result")}`;
  }
  authSelect.addEventListener("change", showAuth);
  showAuth();
}

function renderIngestion(summary, plan, scenarios) {
  const measurement = scenarios.measurements.full_core;
  document.querySelector("[data-run-metrics]").innerHTML = `
    <div class="card"><strong>${measurement.discovered["powerbi.modified_workspaces"]}</strong> workspaces discovered</div>
    <div class="card"><strong>${measurement.discovered["graph.users"]}</strong> users discovered</div>
    <div class="card"><strong>${measurement.tasks}</strong> tasks generated</div>
    <div class="card"><strong>${measurement.requests}</strong> API requests</div>`;
  document.querySelector("[data-run-outcome]").textContent = `Run outcome: ${summary.status}. Duration: ${measurement.duration_seconds} seconds. Unauthorized restricted tasks: ${summary.status_counts.unauthorized}. Groups: ${measurement.discovered["graph.groups"]}. Datasets: ${measurement.discovered["powerbi.admin_datasets"]}. Reports: ${measurement.discovered["powerbi.admin_reports"]}.`;
  const sourceFilter = document.querySelector("#task-source");
  const statusFilter = document.querySelector("#task-status");
  fillSelect(sourceFilter, unique(summary.tasks.map((task) => task.source_id)));
  fillSelect(statusFilter, unique(summary.tasks.map((task) => task.status)));
  const body = document.querySelector("[data-task-body]");
  function draw() {
    const rows = summary.tasks.filter((task) => (!sourceFilter.value || task.source_id === sourceFilter.value) && (!statusFilter.value || task.status === statusFilter.value));
    body.innerHTML = rows.map((task) => `<tr><td>${escapeHtml(task.source_id)}</td><td>${escapeHtml(task.resource_id || "tenant")}</td><td class="status-text">${escapeHtml(task.status)}</td><td>${task.requests}</td></tr>`).join("");
  }
  sourceFilter.addEventListener("input", draw);
  statusFilter.addEventListener("input", draw);
  draw();
  document.querySelector("[data-plan]").innerHTML = plan.tasks.slice(0, 8).map((task) => `<li>${escapeHtml(task.source_id)}: ${escapeHtml(task.status)}${task.depends_on ? " after " + task.depends_on.map(escapeHtml).join(", ") : ""}</li>`).join("");
}

function renderComparison(data) {
  document.querySelector("[data-comparison]").innerHTML = `
    <table><thead><tr><th>Measurement</th><th>Full scan</th><th>Incremental scan</th></tr></thead><tbody>
    <tr><td>Eligible workspaces</td><td>${data.eligible_workspaces}</td><td>${data.eligible_workspaces}</td></tr>
    <tr><td>Modified workspaces</td><td>${data.eligible_workspaces}</td><td>${data.modified_workspaces}</td></tr>
    <tr><td>Batch size</td><td>${data.batch_size}</td><td>${data.batch_size}</td></tr>
    <tr><td>Discovery requests</td><td>${data.full.requests.discovery}</td><td>${data.incremental.requests.discovery}</td></tr>
    <tr><td>Scanner submissions</td><td>${data.full.requests.submit}</td><td>${data.incremental.requests.submit}</td></tr>
    <tr><td>Polling requests</td><td>${data.full.requests.poll}</td><td>${data.incremental.requests.poll}</td></tr>
    <tr><td>Result requests</td><td>${data.full.requests.result}</td><td>${data.incremental.requests.result}</td></tr>
    <tr><td>Total requests in this scope</td><td>${data.full.requests.total}</td><td>${data.incremental.requests.total}</td></tr>
    <tr><td>Workspaces scanned</td><td>${data.full.workspaces_scanned}</td><td>${data.incremental.workspaces_scanned}</td></tr>
    <tr><td>Scanner batches</td><td>${data.full.batches}</td><td>${data.incremental.batches}</td></tr>
    <tr><td>Local duration, seconds</td><td>${data.full.duration_seconds}</td><td>${data.incremental.duration_seconds}</td></tr>
    <tr><td>Completeness</td><td class="status-text">${escapeHtml(data.full.status)}</td><td class="status-text">${escapeHtml(data.incremental.status)}</td></tr>
    </tbody></table>`;
}

document.addEventListener("click", async (event) => {
  const button = event.target.closest("[data-copy]");
  if (!button) return;
  await navigator.clipboard.writeText(button.getAttribute("data-copy"));
  button.textContent = "Copied";
});

renderSimpleArchitecture();
bindDialogs();
renderArchitecture();
Promise.all([
  loadJson("source-catalog.json"),
  loadJson("simulator-playground.json"),
  loadJson("core-run-summary.json"),
  loadJson("core-run-plan.json"),
  loadJson("scenario-results.json"),
  loadJson("workspace-incremental-comparison.json")
]).then(([catalog, simulator, summary, plan, scenarios, comparison]) => {
  renderCatalog(catalog);
  renderSimulator(simulator);
  renderIngestion(summary, plan, scenarios);
  renderComparison(comparison);
}).catch(() => {
  document.querySelector("[data-load-error]").hidden = false;
});
