/* Renders docs/portfolio.json as the Selected Work section. */

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function renderSelectedWork(data) {
  const mount = document.querySelector("[data-selected-work]");
  const projects = data.selectedWork || [];
  mount.innerHTML = projects.map((project) => {
    const status = project.status
      ? `<p class="status"><span class="dot" aria-hidden="true"></span>${escapeHtml(project.status)}</p>`
      : "";
    const source = project.links && project.links.source
      ? `<a href="${escapeHtml(project.links.source)}">Source code</a>`
      : "";
    return `<article class="work-card">
      <p class="eyebrow">${escapeHtml(project.category)}</p>
      ${status}
      <h3>${escapeHtml(project.name)}</h3>
      <p>${escapeHtml(project.summary)}</p>
      <p class="actions"><a href="${escapeHtml(project.links.caseStudy)}">Case study</a>${source}</p>
    </article>`;
  }).join("");
}

async function renderPortfolio() {
  const response = await fetch("portfolio.json");
  if (!response.ok) {
    throw new Error("portfolio.json could not be loaded");
  }
  renderSelectedWork(await response.json());
}

renderPortfolio().catch(() => {
  const mount = document.querySelector("[data-selected-work]");
  if (mount) {
    mount.innerHTML = '<p>The project list could not be loaded. Case studies remain available at <a href="trading-intelligence.html">Trading Performance Intelligence</a>, <a href="executive-sales-profitability.html">Executive Sales &amp; Profitability Intelligence</a>, <a href="platform-intelligence.html">Power BI &amp; Fabric Platform Intelligence</a>, and <a href="chief-of-staff.html">AI-Powered Chief of Staff</a>.</p>';
  }
});
