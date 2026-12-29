const ASSET = "assets/platform-intelligence/python-demo.json";

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function tableFromSample(rows) {
  if (!rows.length) return "<p>No records were returned on this page.</p>";
  const fields = Object.keys(rows[0]);
  const head = fields.map((field) => `<th>${escapeHtml(field)}</th>`).join("");
  const body = rows.map((row) => `<tr>${fields.map((field) => `<td>${escapeHtml(row[field])}</td>`).join("")}</tr>`).join("");
  return `<div class="table-wrap"><table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>`;
}

function renderExample(example) {
  const result = example.result;
  const continuation = result.continuation ? "More pages were available." : "This page completed the source.";
  return `
    <div class="demo-grid">
      <div class="demo-block">
        <h4>Source</h4>
        <p>${escapeHtml(example.family)} · ${escapeHtml(example.source_id)}</p>
        <h4>Python</h4>
        <pre>${escapeHtml(example.python)}</pre>
        <p>Recorded from this Python call.</p>
      </div>
      <div class="demo-block">
        <h4>Recorded output</h4>
        ${tableFromSample(result.sample)}
        <p class="result-line">HTTP ${escapeHtml(result.status)} · ${escapeHtml(result.count)} records on this page. ${continuation}</p>
      </div>
    </div>`;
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
