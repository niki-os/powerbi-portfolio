# Evidence validation results

Executed on 17 December 2026 with Python 3.12.10 from `projects/platform-intelligence`.

## Generation

Command: `python -m generation.generate_evidence`

| Measure | Result |
| --- | --- |
| Activity events | 20,000 |
| Refresh attempts | 3,080 |
| Weekly and assessment snapshots | 42 |
| Workspaces | 24 |
| Reports on 15 Dec | 48 |
| Semantic models | 28 |
| People | 18 |
| Capacity hour rows | 24,480 |
| Gateway intervals | 12,264 |
| Ownership rows | 75 |
| Incidents | 20 |
| Fixture files | 614 |
| Fixture size | 25.7 MB |
| Generation time | about 20 seconds |

Repeated generation is covered by `test_generation_is_byte_identical`. The independent checker `validation/validate_evidence.py` passed, including generation-manifest checksums. It does not calculate KPI actuals or scores.

## Historical ingestion

Command: `python -m platform_intelligence replay --runtime %TEMP%\kinfield-bronze`

| Measure | Result |
| --- | --- |
| Manifests | 4,180 |
| Incomplete extractions | 0 |
| Runtime | 278 seconds |
| Bronze size | 42.3 MB |
| Bronze files | 18,235 |

`extracted_at` for that replay is 16 Dec 2026. `observation_at` is the snapshot date or the activity window end. `source_file_bytes` is recorded for supplementary manifests. Refresh extracts that exceed 60 rows are `source_coverage: truncated` and can still be ingestion-complete.

The 15 Aug activity file is absent. The replay does not write an empty extract for that day. The 31 Aug excess-access workspace is listed as a skipped access extract.

## Regression

Command: `python -m pytest -q` from `projects/platform-intelligence`.

| Measure | Result |
| --- | --- |
| Executed | 44 |
| Passed | 44 |
| Failed | 0 |
| Skipped | 0 |
| Not executed | 0 |
| Runtime | 293 seconds |

The previous 38 Prompt 24 tests remain in `tests/unit` and `tests/integration/test_smoke.py`. The six Kinfield tests in `tests/integration/test_kinfield.py` cover byte-identical generation, historical fixture selection, observation versus extraction time, logical duplicates, separation of validation-only fixtures, and a full-history replay.
