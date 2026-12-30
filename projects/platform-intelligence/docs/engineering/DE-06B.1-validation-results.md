# DE-06B.1 validation results

## Independent checks

`validation/validate_de06b1.py` executed 1,581 independent checks and passed. Evidence: `de06b1-evidence/independent-validation.json`.

All 21 implemented tables were independently validated. All 35 implemented metadata attributes were independently validated. Attribute matrix: `silver-v2-attribute-validation-matrix.csv`.

Lakehouse inventory is absent from `kinfield-metadata-acquisition-1` and independently validated on `kinfield-silver-validation-1`.

## Missing scenarios

| Scenario | Fixture | Outcome |
| --- | --- | --- |
| E Resource rename | `kinfield-silver-validation-1` | Passed |
| G Late-arriving evidence | `kinfield-silver-validation-1` | Passed |
| P Unauthorized membership | `kinfield-silver-validation-1` | Passed |
| S Complete-empty evidence | `kinfield-silver-validation-1` | Passed |

Evidence: `de06b1-evidence/scenario-results.json`.

## Incremental and recovery

Incremental output reconciled with a clean full rebuild. A repeated unchanged capacity payload increased capacity observations from 2 to 4 and preserved earlier history. Recovery faults failed closed and reruns matched the clean rebuild. Evidence: `de06b1-evidence/incremental-correctness.json`.

## Publication

Published CSV row counts matched validated Parquet output for all 21 tables. Completeness records are 154. Evidence: `de06b1-evidence/publication-validation.json`.

## DuckDB consumption

Metadata baseline:

- 25 artifact identities
- 81 artifact observation rows
- `current_artifact_inventory` returns 24 identities with inventory observations
- placeholder artifact `22222222-2222-2222-2222-222222222222` remains type Unknown and has no inventory observation

`entity_inventory_counts` and `historical_observation_counts` distinguish identity counts from observation counts.

## Tests

- `tests/unit` plus Bronze reader and smoke tests: 125 passed
- Silver v2, Bronze evidence, source contracts, and Bronze reader: 25 passed
- Scanner metadata, metadata integration, ingestion, canonical analytics, and scoring: 52 passed

The intermittent `test_scanner_resume_polls_existing_job` remains a DE-09 gap and was not expanded into this phase.

## Historical analytical regression

`validation/run_de06b1_regression.py` executed in isolated runtime directories and exited 0.

| Stage | Exit | Elapsed seconds |
| --- | --- | --- |
| generate | 0 | 9.726 |
| validate-evidence | 0 | 12.699 |
| replay | 0 | 368.741 |
| recover-activity | 0 | 0.478 |
| verify-bronze-integrity | 0 | 126.202 |
| build-analytics | 0 | 263.405 |
| run-assessments | 0 | 2.014 |
| validate_analytics | 0 | 38.397 |
| validate_inventory_hygiene | 0 | 36.616 |
| validate_scoring | 0 | 2.335 |
| validate-silver | 0 | 0.702 |
| export-analytics | 0 | 0.974 |
| export-scoring | 0 | 0.750 |

Observed official results:

- 19,932 activity events
- 2,881 refreshes
- 44 snapshots
- 4,423 replay manifests
- 19,997 Silver activity records
- 176 KPI actual rows
- 176 KPI score rows
- 48 subject score rows
- 8 platform assessment rows
- 32 critical condition rows
- 171 improvement opportunity rows
- December 15 platform score `71.64272297979521`
- analytics hash `8F5E0ABED6E04A20F319BE7F561B0E9ED5D3507983D56AFB117DE94A0A084F59`
- scoring hash `33D7B5526239ABB75F2BC3F1DA48130ABEA7A6B48D8F5A933BDEA2D3ACD4BF22`

`build-analytics` continues to run legacy Silver and Gold. Gold was not redirected to Silver v2. Evidence: `de06b1-evidence/historical-regression.json` and `de06b1-evidence/legacy-export-validation.json`.

## Performance

Local median metadata full transform: 0.907 seconds. Unchanged incremental reuse: 0.690 seconds. Parsed-payload reuse: 0. These measurements are local and small-baseline only.

## Remaining limitations

- Native definition parsing remains DE-06C.
- Cross-workspace binding resolution remains DE-06D.
- Incremental new-evidence processing rebuilds the selected observation set.
- Enterprise-scale performance remains DE-10.
- Graph membership limitations remain visible.
- Placeholder supplementary identifiers remain unresolved.
- Resource recreation after deletion was not present in the validation fixtures.
