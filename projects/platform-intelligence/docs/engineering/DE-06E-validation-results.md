# DE-06E validation results

## Independent checks

`validation/validate_de06e.py` executed 254 independent checks and passed. Evidence: `de06e-evidence/independent-validation.json`.

Expected events, operations, classifications, and refresh statuses were derived from independent Bronze payload inspection and the approved taxonomy file. Production transformation functions were not used to generate expected outputs.

## Scenarios

`validation/run_de06e_scenarios.py` executed scenarios A through BZ. All 78 scenarios passed. Evidence: `de06e-evidence/scenario-results.json`.

## SQL

All 32 required DuckDB queries executed against actual transformed evidence. Evidence: `de06e-evidence/sql-results.json`.

## Incremental and recovery

Incremental outputs matched a clean full rebuild after documented execution-field normalization. Interrupted transformation recovery succeeded. Evidence: `de06e-evidence/incremental-correctness.json`.

## Publication

Published metadata-baseline operational CSVs matched runtime row counts. Evidence: `de06e-evidence/publication-validation.json`.

## Regression

DE-06D independent validation remained 22,176 checks passed. Historical analytical regression preserved expected analytics hash `8F5E0ABED6E04A20F319BE7F561B0E9ED5D3507983D56AFB117DE94A0A084F59` and scoring hash `33D7B5526239ABB75F2BC3F1DA48130ABEA7A6B48D8F5A933BDEA2D3ACD4BF22`. Evidence: `de06e-evidence/historical-regression.json`.

The intermittent Scanner resume test remains a DE-09 gap.

## Limitations

- Approved catalog columns are thinner than some narrative attributes.
- Metadata-baseline indirect attribution is incomplete because binding evidence arrived after the events.
- Gateway inventory and employment status are missing on the metadata baseline.
- Incident status history is retained on completeness records rather than the incident table.
- Gold has not been redirected to Silver v2.
