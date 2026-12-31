# Gold Power BI compatibility plan

DE-07A does not modify the Power BI semantic model, PBIP files, report definitions, or report pages.

## Current Platform Intelligence model

Import model. `DimDate` covers 1 April 2026 through 15 December 2026. Assessment Key is `date|version`. Original and restated August are separate rows. Default trend uses the restated August version when present.

Imported tables include assessment, scoring, contribution, and inventory diagnostic tables. Operational event facts are not imported.

Existing measures distinguish official actuals, scores, and scenario results. Scenario tables are disconnected. Inventory diagnostics do not filter official scores.

The PBIP project is generated locally and is not committed. Sample CSVs in `sample-data/` are the repository-browsable Power BI inputs.

## Required analytical grains

- Assessment identity
- Assessment and KPI
- Assessment and content item
- Assessment and owner observation
- Assessment and semantic model
- Assessment and report binding
- Assessment and workspace role

## Proposed migration path

1. Keep current sample exports authoritative through DE-07F.
2. Implement as-of Gold dimensions and assessment outputs that can reproduce current imported grains.
3. Provide a compatibility export that preserves current table names, display columns, and Assessment Key until a later owner-approved model change.
4. After cutover, optionally expose reusable Gold facts that the current report does not import.

## Anticipated breaking changes

- Last-snapshot `DimWorkspace`, `DimContent`, and `DimSemanticModel` will no longer be the historical source of names.
- Diagnostic facts must remain assessment-relative.
- Assessment Key must remain `date|version`.
- Official versus restated August rows must remain distinct.
- Scoring outputs must remain separable from reusable facts.

No Power BI change is authorized in DE-07A. Compatibility export work belongs to DE-07E and DE-07F.
