# DE-06D validation results

## Independent checks

`validation/validate_de06d.py` executed 22,176 independent checks and passed. Evidence: `de06d-evidence/independent-validation.json`.

All 6 implemented DE-06D tables were independently validated. Newly implemented attributes recorded in `silver-v2-attribute-validation-matrix.csv` were independently validated. The shared matrix now contains 102 independently validated or subset-validated attributes.

Expected bindings, field resolutions, and DAX references were derived from independent Bronze inspection and independent expression scans. Production resolvers were not used to generate expected results.

Independent expected DAX sets for Revenue, Gross Profit, comments, strings, quoted identifiers, and variables matched the documented subset. Within that tested supported scope, no false positives or false negatives were recorded. Fixture accuracy is not a claim of comprehensive DAX or M parser accuracy.

## Scenarios

`validation/run_de06d_scenarios.py` executed scenarios A through AO against actual transformed evidence. Evidence: `de06d-evidence/scenario-results.json`.

| Scenario | Outcome |
| --- | --- |
| A Same-workspace report binding | Passed |
| B Cross-workspace report binding | Passed |
| C Shared semantic model | Passed |
| D Missing model target | Passed |
| E Conflicting binding evidence | Passed |
| F Canonical cross-format identity | Passed |
| G Ambiguous cross-format identity | Passed |
| H Duplicate names | Passed |
| I Native lineage-supported rename | Passed |
| J Unsupported rename continuity | Passed |
| K Direct visual measure reference | Passed |
| L Direct visual column reference | Passed |
| M Aggregated column reference | Passed |
| N Ambiguous field reference | Passed |
| O Incomplete target model | Passed |
| P Qualified DAX references | Passed |
| Q Unqualified DAX references | Passed |
| R Quoted and escaped identifiers | Passed |
| S Comments and string literals | Passed |
| T Variables and local identifiers | Passed |
| U Measure dependency chain | Passed |
| V Repeated dependency references | Passed |
| W Dynamic or unsupported expression | Passed |
| X Supported Power Query dependency | Passed |
| Y Dependency cycle | Passed |
| Z Reverse impact traversal | Passed |
| AA Capacity reassignment | Passed |
| AB Relationship removal | Passed |
| AC Incomplete parent evidence | Passed |
| AD Late-arriving evidence | Passed |
| AE Unresolved reference re-resolution | Passed |
| AF Historical reference resolution | Passed |
| AG Source conflict persistence | Passed |
| AH Relationship completeness propagation | Passed |
| AI Durable temporal reconstruction | Passed |
| AJ Incremental equivalence | Passed |
| AK Interrupted transformation recovery | Passed |
| AL Restricted metadata safety | Passed |
| AM Publication consistency | Passed |
| AN Historical analytical regression | Passed |
| AO Baseline isolation | Passed |

## Incremental and recovery

Incremental output reconciled with a clean full rebuild after execution fields were excluded. Recovery faults failed closed and reruns matched the clean rebuild. Evidence: `de06d-evidence/incremental-correctness.json`.

Efficient incremental reuse is not claimed.

## Publication

Published CSV row counts matched validated Parquet output. Restricted tables were not published. Evidence: `de06d-evidence/publication-validation.json`.

## Compatibility

- DE-06B independent validation: passed against `runtime/de05-samples` Bronze and current Silver v2 output
- DE-06B.1 independent validation: 1,702 checks passed
- DE-06C independent validation: 16,151 checks passed
- Unit tests: 14 passed (`tests/unit/test_silver_v2.py` and `tests/unit/test_silver_v2_lineage.py`)

## Historical analytical regression

Historical analytical regression completed with exit code 0. Evidence: `de06d-evidence/historical-regression.json`.

- Official December 15 platform score: `71.64272297979521`
- Expected analytics hash: `8F5E0ABED6E04A20F319BE7F561B0E9ED5D3507983D56AFB117DE94A0A084F59`
- Expected scoring hash: `33D7B5526239ABB75F2BC3F1DA48130ABEA7A6B48D8F5A933BDEA2D3ACD4BF22`

Independent KPI, Inventory Hygiene, and scoring validators passed. Gold remained on legacy Silver. Expected analytical results were not regenerated from the implementation under test.

## Remaining limitations

- Focused DAX and M parser subsets
- Hierarchy-to-column lineage is not claimed
- `report_bookmark` remains schema-only
- Metadata baseline does not record `source_observation_time`
- Restricted expressions remain unpublished
- Scanner relationship schema remains undocumented
- The intermittent Scanner resume test remains a DE-09 gap
