# Silver structural publication results

Eligible DE-06C tables were published from validated Parquet output under `sample-data/silver/`. Existing DE-06B samples were extended, not replaced.

Restricted tables are not published:

- `model_expression`
- `model_data_source`
- `semantic_model_definition_observation`

`report_bookmark` is published as schema-only because the acquired fictional definitions contain an empty bookmarks part.

Publication validation confirmed CSV row counts match runtime Parquet, report-to-page and page-to-visual joins remain intact, and enterprise-origin publication is rejected.

Evidence: `de06c-evidence/publication-validation.json`.
