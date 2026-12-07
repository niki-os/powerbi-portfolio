# Power BI & Microsoft Fabric Portfolio

Developer-focused Power BI projects demonstrating semantic modeling, DAX, Power Query, interactive reporting, validation, and AI-assisted report authoring.

**Portfolio website:** https://niki-os.github.io/powerbi-portfolio/ (available after GitHub Pages is enabled)

## Projects

| Project | Status | Skills |
| --- | --- | --- |
| [Trading Performance Intelligence](projects/trading-intelligence/README.md) | Completed | Power Query, DAX, star schema, interactive reporting |
| [Financial Intelligence](projects/financial-intelligence/README.md) | Planned | Financial modeling, variance analysis, report UX |
| [Fabric Data Platform](projects/fabric-data-platform/README.md) | Planned | Lakehouse, pipelines, semantic model |
| [Platform Observability](projects/platform-observability/README.md) | Planned | Monitoring, usage analysis, optimization |

The initial Financials report was an MCP/CLI learning exercise, not a published portfolio project. Trading Performance Intelligence is the first completed case study. Its site page is [docs/trading-intelligence.html](docs/trading-intelligence.html). The report is not embedded online.

## Development tools

Power BI Desktop, PBIP/PBIR, TMDL, Power BI Authoring MCP, Microsoft report-authoring skills, and Cursor. AI-generated changes are reviewed and validated rather than assumed correct.

## Working locally

1. Clone this repository.
2. Create a feature branch.
3. Keep datasets synthetic, public, or explicitly sanitized.
4. Build and validate the Power BI project in Desktop and with the report-authoring CLI.
5. Add screenshots and documentation only after reviewing them.

See [agent instructions](AGENTS.md), [project template](shared/templates/PROJECT-README.md), and [learning log](learning-log/README.md).

## Privacy and publishing

Never commit real trading account information, proprietary employer artifacts, secrets, tokens, raw personal exports, or sensitive data. This repository is public. Use synthetic datasets for demonstrations. Review Power BI source files for connection strings, personal paths and hidden metadata before committing.
