# Silver repository publication plan

Status: approved architecture. DE-06B published actual transformed CSV samples for implemented tables under `sample-data/silver/`.

## Location

`projects/platform-intelligence/sample-data/silver/`

Existing Bronze samples and Power BI export datasets are not overwritten.

## Structure

- `README.md`
- `table-index.csv`
- `sample-manifest.json`
- `schemas/`
- domain folders matching the approved catalog
- `examples/`

## Rules

- Samples originate from actual Silver transformation output.
- Related tables keep joinable keys.
- Large tables use documented representative sampling.
- Empty tables receive schema-only CSV files that state whether the table is empty, unavailable, or not yet implemented.
- Publication rejects enterprise-origin and unknown-origin evidence.
- Restricted expressions are not published in general samples.

POC 10 demonstrated related-key selection for workspace, report, page, visual, model, measure, and column. Those temporary keys were not published as Silver datasets.

## Incremental publication

Each implementation phase publishes actual CSV samples for the tables it implements. DE-06F produces the complete integrated sample set and final index.

DE-06A publishes the proposed table catalog and schema contracts only.

## Git visibility

`.gitignore` now allows `sample-data/silver/**/*.csv` so later implemented samples can be committed. No such CSV files are created in DE-06A.
