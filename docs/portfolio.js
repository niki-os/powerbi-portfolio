/* Renders docs/portfolio.json. Edit that file to add a project, change a status, add a case-study link, or change the featured project. */

const allowedStatuses = ["Coming soon!", "In Development"];

const icons = {
  analytics: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 19V5M4 19h16"/><path d="M8 16v-4M12 16V8M16 16v-6"/></svg>',
  automation: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 12a8 8 0 0 1-13.7 5.6L4 16"/><path d="M4 12a8 8 0 0 1 13.7-5.6L20 8"/><path d="M20 4v4h-4M4 20v-4h4"/></svg>',
  architecture: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3 20 7.5 12 12 4 7.5 12 3Z"/><path d="M4 12.5 12 17l8-4.5"/><path d="M4 16.5 12 21l8-4.5"/></svg>',
  personal: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 10.5 12 4l8 6.5V20a1 1 0 0 1-1 1h-5v-6H10v6H5a1 1 0 0 1-1-1v-9.5Z"/></svg>'
};

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function allProjects(data) {
  return data.categories.flatMap((category) =>
    category.projects.map((project) => ({ ...project, categoryId: category.id }))
  );
}

function statusMarkup(status) {
  if (!allowedStatuses.includes(status)) {
    return "";
  }
  return `<span class="status"><span class="dot" aria-hidden="true"></span>${escapeHtml(status)}</span>`;
}

function renderFeatured(data) {
  const mount = document.querySelector("[data-featured]");
  const project = allProjects(data).find((item) => item.id === data.featuredId);
  if (!project) {
    mount.innerHTML = "<p>The featured project is not listed in the portfolio data.</p>";
    return;
  }
  const tags = (project.tags || [])
    .map((tag) => `<li>${escapeHtml(tag)}</li>`)
    .join("");
  const caseStudy = project.links && project.links.caseStudy
    ? `<a href="${escapeHtml(project.links.caseStudy)}">Case study</a>`
    : "";
  const source = project.links && project.links.source
    ? `<a href="${escapeHtml(project.links.source)}">Source code</a>`
    : "";
  const image = project.image
    ? `<figure class="featured-figure"><img src="${escapeHtml(project.image)}" alt="${escapeHtml(project.imageAlt || project.name)}"></figure>`
    : "";
  mount.innerHTML = `
    <div class="featured-copy">
      <p class="eyebrow" id="featured-title">Featured project</p>
      ${statusMarkup(project.status)}
      <h3 class="featured-name">${escapeHtml(project.name)}</h3>
      <p>${escapeHtml(project.summary)}</p>
      ${tags ? `<ul class="tags">${tags}</ul>` : ""}
      <p class="actions">${caseStudy}${source}</p>
    </div>
    ${image}`;
  mount.setAttribute("aria-labelledby", "featured-title");
}

function renderCategories(data) {
  const mount = document.querySelector("[data-categories]");
  mount.innerHTML = data.categories.map((category) => {
    const projects = category.projects.map((project) => {
      const link = project.links && project.links.caseStudy
        ? `<a href="${escapeHtml(project.links.caseStudy)}">Case study</a>`
        : "";
      return `<li class="project-row">
        <div class="project-head"><h4>${escapeHtml(project.name)}</h4>${statusMarkup(project.status)}</div>
        <p>${escapeHtml(project.summary)}</p>
        ${link}
      </li>`;
    }).join("");
    return `<article class="category" id="${escapeHtml(category.id)}" data-accent="${escapeHtml(category.accent)}">
      <div class="category-head">
        <span class="icon">${icons[category.id] || ""}</span>
        <div>
          <h3>${escapeHtml(category.name)}</h3>
          <p class="tagline">${escapeHtml(category.tagline)}</p>
        </div>
      </div>
      <ul class="project-list">${projects}</ul>
    </article>`;
  }).join("");
}

async function renderPortfolio() {
  const response = await fetch("portfolio.json");
  if (!response.ok) {
    throw new Error("portfolio.json could not be loaded");
  }
  const data = await response.json();
  renderFeatured(data);
  renderCategories(data);
}

function equalizeCategories() {
  const cards = [...document.querySelectorAll(".category")];
  cards.forEach((card) => {
    card.style.minHeight = "";
  });
  if (!cards.length || window.matchMedia("(max-width: 800px)").matches) {
    return;
  }
  const tallest = Math.max(...cards.map((card) => card.getBoundingClientRect().height));
  cards.forEach((card) => {
    card.style.minHeight = `${Math.ceil(tallest)}px`;
  });
}

window.addEventListener("resize", equalizeCategories);

renderPortfolio().then(equalizeCategories).catch(() => {
  const mount = document.querySelector("[data-categories]");
  if (mount) {
    mount.innerHTML = '<p>The project list could not be loaded. Case studies remain available at <a href="trading-intelligence.html">trading-intelligence.html</a>, <a href="executive-sales-profitability.html">executive-sales-profitability.html</a>, and <a href="chief-of-staff.html">chief-of-staff.html</a>.</p>';
  }
});
