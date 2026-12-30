# DE-06B validation results

Status: Silver v2 scenarios, independent payload checks, SQL examples, publication checks, and historical analytical regression executed.

## Independent validation

`validation/validate_de06b_silver.py` inspected Bronze payloads through `BronzeEvidenceReader` and compared them with Silver Parquet output.

Checked independently:

- workspace identities from Scanner payloads
- report identities from Scanner payloads
- semantic model identities from Scanner payloads
- user identities from Graph payloads
- group identities from Graph payloads
- capacity identities from capacity payloads
- deterministic workspace keys
- duplicate report display names remaining distinct
- workspace role assignment coverage against access payloads
- provenance origins limited to fictional sources

Result: passed. Evidence: `de06b-evidence/independent-validation.json`.

## Unit tests

`tests/unit/test_silver_v2.py`: 6 passed.

Covered contract loading, tenant-scoped keys, display-name non-identity, observation versus entity identity, cutoff exclusion, and workspace reconciliation fallback.

## Scenarios

`validation/run_de06b_scenarios.py` originally recorded 32 of 32 scenarios as passed. Evidence: `de06b-evidence/scenario-results.json`. That original file is preserved.

DE-06B.1 correction: a scenario cannot be marked passed solely because related code exists or because the metadata baseline lacks the required condition. Corrected original outcomes:

| Scenario | Original recorded outcome | Corrected DE-06B outcome |
| --- | --- | --- |
| E Resource rename | passed, with a limitation note | Not executed |
| G Late-arriving evidence | passed, with a limitation note | Not executed |
| I Changed payload | passed, with a limitation note | Partially validated |
| P Unauthorized membership | passed, with a limitation note | Not executed |
| S Complete empty | passed, with a limitation note | Not executed |
| AE Historical analytical regression | passed, executed separately | Passed |

The remaining originally recorded scenarios keep their original execution evidence. DE-06B.1 executed E, G, P, and S on `kinfield-silver-validation-1`. See `DE-06B.1-validation-results.md`.

## SQL examples

Examples A through L executed against actual Parquet or published CSV output. Results: `de06b-evidence/sql-results.json`.

| Example | Result rows |
| --- | --- |
| A Workspace inventory | 3 |
| B Workspace artifact inventory | 81 |
| C Capacity placement | 3 |
| D Directory principals | 7 |
| E Group membership | 8 |
| F Workspace access | 16 |
| G Artifact permissions | 57 |
| H Historical inventory | 9 |
| I Incomplete evidence | 18 |
| J Source conflicts | 9 |
| K Evidence traceability | 9 |
| L Repository sample joins | 4 result sets |

## Publication

21 implemented tables published. Table index contains one row per implemented table.

## Historical analytical regression

`validation/run_de06b_regression.py` executed in isolated runtime directories and exited 0.

| Stage | Exit | Elapsed seconds |
| --- | --- | --- |
| generate | 0 | 9.437 |
| validate-evidence | 0 | 17.030 |
| replay | 0 | 357.477 |
| recover-activity | 0 | 0.566 |
| verify-bronze-integrity | 0 | 134.211 |
| build-analytics | 0 | 188.696 |
| run-assessments | 0 | 1.144 |
| validate_analytics | 0 | 24.614 |
| validate_inventory_hygiene | 0 | 20.212 |
| validate_scoring | 0 | 1.505 |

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

Gold continued to consume legacy Silver. Evidence: `de06b-evidence/historical-regression.json`.

## Remaining limitations

- Native definition parsing is not implemented.
- Cross-workspace binding resolution remains DE-06D.
- Isolated fixtures were not added for rename, late arrival, unauthorized membership, or complete-empty membership.
- Incremental reuse on this small baseline was not faster than a full rebuild.
- Enterprise access control is not implemented.
