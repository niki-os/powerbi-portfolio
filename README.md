# Niki Bird-Keith

Public technology portfolio for business intelligence, automation, systems engineering, and practical problem-solving.

**Portfolio website:** https://niki-os.github.io/powerbi-portfolio/

The published URL stays on this repository. The site documents finished work in detail. Coming soon names are roadmap entries.

## Homepage data

Edit [docs/portfolio.json](docs/portfolio.json) to change the site. [docs/portfolio.js](docs/portfolio.js) renders that file. No build step is required.

To add a project, add an object to a category `projects` array:

- `id`: stable lowercase identifier
- `name`: display name
- `status`: `Coming soon!` or `In Development`. Leave it off when a project has a case study and should not show a status.
- `summary`: one sentence
- `links.caseStudy`: a relative page such as `trading-intelligence.html`, only after that page exists
- `links.source`: a public repository URL, only when that source is meant to be public
- `tags`, `image`, and `imageAlt`: used when the project is featured

Set `featuredId` to the `id` of the project that should appear in the featured section. Add a case-study link only when the page exists. Do not add a category page for a roadmap entry.

## Categories

| Category | Project | Status | Where it lives |
| --- | --- | --- | --- |
| Analytics & BI | [Trading Performance Intelligence](projects/trading-intelligence/README.md) | | [Case study](docs/trading-intelligence.html) |
| Analytics & BI | [Executive Sales & Profitability Intelligence](projects/executive-sales-profitability/README.md) | | [Case study](docs/executive-sales-profitability.html) |
| Analytics & BI | Fabric Analytics Platform | Coming soon! | Folder remains `projects/fabric-data-platform/` |
| Automation | Automated Cleanup | Coming soon! | Homepage description only |
| Automation | Automated Provisioning | Coming soon! | Homepage roadmap only |
| Architecture & Engineering | [Platform Observability](projects/platform-observability/README.md) | Coming soon! | `projects/platform-observability/` |
| Architecture & Engineering | AI Report Authoring Agent | Coming soon! | Homepage roadmap only |
| Personal Projects | [AI-Powered Chief of Staff](docs/chief-of-staff.html) | | Case study |
| Personal Projects | Intelligent Household Management | Coming soon! | Public description only |

Trading Performance Intelligence is the featured project. [Executive Sales & Profitability Intelligence](docs/executive-sales-profitability.html) is the second Power BI case study. [AI-Powered Chief of Staff](docs/chief-of-staff.html) is the personal-systems case study. Each Power BI case study embeds its published report. The public `DataFolder` parameter remains a placeholder that must be set to a local `sample-data` path before refresh.

## Development tools

Power BI Desktop, PBIP/PBIR, TMDL, Power BI Authoring MCP, Microsoft report-authoring skills, and Cursor. AI-generated changes are reviewed and validated rather than assumed correct.

## Working locally

1. Clone this repository.
2. Create a feature branch.
3. Keep datasets synthetic, public, or explicitly sanitized.
4. Build and validate a Power BI project in Desktop and with the report-authoring CLI.
5. Add screenshots and documentation only after reviewing them.

See [agent instructions](AGENTS.md), [project template](shared/templates/PROJECT-README.md), and [learning log](learning-log/README.md).

## Privacy and publishing

Never commit real trading account information, proprietary employer artifacts, secrets, tokens, raw personal exports, or sensitive data. This repository is public. Use synthetic datasets for demonstrations. Review Power BI source files for connection strings, personal paths, and hidden metadata before committing. The Chief of Staff case study uses fictional demonstrations and does not include the private operating instructions. Other personal-project roadmap entries use public descriptions only.
