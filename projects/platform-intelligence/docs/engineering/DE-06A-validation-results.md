# DE-06A validation results

Status: architecture, contract, and proof-of-concept validation. No Silver transformations were implemented.

## Contract validation

Command: `python validation/validate_de06a_contracts.py`

Result: passed.

- Tables: 85
- Metadata mappings: 97
- Contract status: `proposed_de06a_design`
- Failures: none

Contract validation does not establish transformation correctness.

## Proofs of concept

Command: `python validation/run_de06a_pocs.py runtime/de05-samples runtime/de06a-poc-results.json`

Result: all 10 POCs passed. Evidence: [de06a-evidence/poc-results.json](de06a-evidence/poc-results.json).

| POC | Result | Notes |
| --- | --- | --- |
| 1 Bronze reader | Passed | Scanner, PBIR, and TMDL evidence retrieved; integrity 122/122 |
| 2 Parsing feasibility | Passed | PBIR 17 parts; PBIR-Legacy 2 parts; TMDL and TMSL observed |
| 3 Identity | Passed | Page, visual, table, measure, and column names present; no immutable measure IDs |
| 4 Cross-workspace binding | Passed | Report workspace 2 binds model workspace 1 |
| 5 Historical selection | Passed | Efficiency runtime cutoff 32 versus later 107 |
| 6 Conflict preservation | Passed | Scanner and definition observations both retained |
| 7 Parquet and DuckDB | Passed | Temporary join succeeded |
| 8 Dependency feasibility | Passed | Simple tokens observed; substring is not a parser |
| 9 Sensitive separation | Passed | Expression and role filter separable from structural names |
| 10 Sample consistency | Passed | Related keys preserved; no Silver CSVs published |

## Architecture checks

Required DE-06A documents and machine-readable contracts are present. Acquisition coverage remains 84 of 97. Silver standardization implemented remains 0.

Expected analytical hashes remain unchanged:

- Analytics: `8F5E0ABED6E04A20F319BE7F561B0E9ED5D3507983D56AFB117DE94A0A084F59`
- Scoring: `33D7B5526239ABB75F2BC3F1DA48130ABEA7A6B48D8F5A933BDEA2D3ACD4BF22`

## Regression

Executed:

- `tests/unit/test_bronze_evidence.py`
- `tests/analytics/test_bronze_reader.py`

Result: 7 passed.

Not executed:

- Full historical evidence-4 replay and analytics validation. Shared executable Silver, Gold, and scoring infrastructure was not changed.
- Full pytest suite.
- Intermittent `test_scanner_resume_polls_existing_job`. This remains an open DE-09 gap.

## Failures and interruptions

No DE-06A validation failures. No interrupted runs. No reruns were required after the final POC and contract validation commands.

## Limitations

- POCs are not production parsers or Silver tables.
- Sample runtime cannot demonstrate late-arriving cutoffs; the efficiency runtime can.
- Scanner schema absence on one complete observation is a completeness distinction.
- Enterprise security and scale are unimplemented.
