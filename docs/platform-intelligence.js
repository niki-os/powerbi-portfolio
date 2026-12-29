const ASSET = "assets/platform-intelligence/python-demo.json";

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function highlight(code) {
  return escapeHtml(code)
    .replace(/(&quot;.*?&quot;|&#39;.*?&#39;)/g, '<span class="tok-str">$1</span>')
    .replace(/\b(from|import|print)\b/g, '<span class="tok-kw">$1</span>')
    .replace(/\b(execute_source|generate_tenant_state|build_client|json_body|status_code)\b/g, '<span class="tok-fn">$1</span>');
}

function previewTable(example) {
  const rows = example.result.sample || [];
  if (!rows.length) return "<p>No records were returned on this page.</p>";
  const fields = example.preview_fields;
  const head = fields.map((field) => `<th>${escapeHtml(field.label)}</th>`).join("");
  const body = rows.map((row) => `<tr>${fields.map((field) => `<td>${escapeHtml(row[field.key])}</td>`).join("")}</tr>`).join("");
  return `<div class="table-wrap"><table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>`;
}

function renderExample(example) {
  const result = example.result;
  const pageNote = result.continuation
    ? "This is the first recorded page, not the complete source count."
    : "This page completed the source.";
  return `
    <p class="api-source"><strong>${escapeHtml(example.display_name)}</strong><code>${escapeHtml(example.method)} ${escapeHtml(example.path)}</code></p>
    <p class="code-label">Python</p>
    <pre>${highlight(example.excerpt)}</pre>
    <p class="excerpt-note">Excerpt. The complete setup is in the technical details below.</p>
    <p class="output-label">Recorded output</p>
    ${previewTable(example)}
    <p class="preview-note">Selected-field preview of the recorded response.</p>
    <p class="result-line">HTTP ${escapeHtml(result.status)} · ${escapeHtml(result.count)} records returned. ${pageNote}</p>
    <details>
      <summary>Full setup code and raw response</summary>
      <p class="tech-meta">Endpoint: <code>${escapeHtml(example.method)} ${escapeHtml(example.endpoint)}</code></p>
      <p class="tech-meta">Source identifier: <code>${escapeHtml(example.source_id)}</code></p>
      <p class="code-label">Complete Python example</p>
      <pre>${highlight(example.python)}</pre>
      <p class="code-label">Original recorded response</p>
      <pre>${escapeHtml(JSON.stringify(result.raw, null, 2))}</pre>
    </details>`;
}

async function startDemo() {
  const panel = document.querySelector("[data-demo]");
  const tabs = [...document.querySelectorAll("[data-example]")];
  if (!panel || !tabs.length) return;
  try {
    const response = await fetch(ASSET);
    if (!response.ok) throw new Error("python demo");
    const payload = await response.json();
    const show = (key) => {
      const example = payload.examples[key];
      panel.innerHTML = renderExample(example);
      panel.setAttribute("aria-labelledby", "tab-" + key);
      tabs.forEach((tab) => tab.setAttribute("aria-selected", String(tab.dataset.example === key)));
    };
    tabs.forEach((tab) => {
      tab.addEventListener("click", () => show(tab.dataset.example));
      tab.addEventListener("keydown", (event) => {
        if (event.key !== "ArrowRight" && event.key !== "ArrowLeft") return;
        event.preventDefault();
        const index = tabs.indexOf(tab);
        const next = event.key === "ArrowRight" ? (index + 1) % tabs.length : (index - 1 + tabs.length) % tabs.length;
        tabs[next].focus();
        show(tabs[next].dataset.example);
      });
    });
    show("workspaces");
  } catch (error) {
    const notice = document.querySelector("[data-load-error]");
    if (notice) notice.hidden = false;
    panel.innerHTML = "<p>The recorded Python example could not be loaded.</p>";
  }
}

startDemo();
