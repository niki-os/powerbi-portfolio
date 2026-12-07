# Portfolio agent instructions

## Purpose
Create polished, trustworthy Power BI development artifacts and document them for hiring managers. Prioritize hands-on reporting and semantic modeling; platform operations are supporting expertise.

## Local tooling
- Power BI Desktop, Power BI Modeling/Authoring MCP, Microsoft `semantic-model-authoring` and `powerbi-report-cli` skills, `powerbi-report-author` CLI.
- Inspect the installed skills and current CLI `--help` rather than assuming specific syntax.
- Prefer PBIP projects, enhanced PBIR report definitions, and TMDL semantic model definitions in version control.
- Use a feature branch for changes and explain files changed.

## Report workflow
1. Understand the business question, dataset, model, measures, and expected results.
2. Draft report layout and field bindings.
3. Build minimal changes; avoid replacing correct existing measures.
4. Validate model and DAX against independently computed expected values.
5. Run PBIR validation, noting any schema skipped due to unavailable downloads.
6. Render in Power BI Desktop; inspect screenshots and slicer/chart interactions.
7. Do not claim a report is finished if it has only file-level validation.
8. Document setup, source, screenshots, decisions, limitations, and tests.

## Safety
- Never publish, deploy, or enable public hosting without explicit instructions.
- Do not use proprietary GM data or internal operational details.
- Do not commit credentials, personal data, account identifiers, unreleased work, or live trading journal exports.
- Public demo data must be synthetic or appropriately licensed.
- Do not claim that AI-generated reports were entirely hand-authored; document AI's role accurately.

## Style
Clear layouts, consistent alignment, accessible contrast, intentional whitespace, readable number formatting, useful tooltips, and a problem-to-insight narrative. Favor simple reproducible solutions.
