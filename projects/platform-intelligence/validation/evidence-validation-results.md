# Evidence validation results

Executed on 21 December 2026 with Python 3.12.10 from `projects/platform-intelligence`.

## Generation

Command: `python -m generation.generate_evidence`

| Measure | Result |
| --- | --- |
| Generator version | `kinfield-evidence-2` |
| Canonical activity events | 19,932 |
| Recovered 15 Aug activity events | 68 |
| Refresh attempts | 3,085 |
| Weekly, assessment, and December snapshots | 44 |
| Workspaces | 24 |
| Reports on 15 Dec | 48 |
| Semantic models | 28 |
| People | 18 |
| Gateway intervals | 12,432 |
| Ownership rows | 78 |
| Lifecycle rows | 76 |
| Fixture files | 635 |
| Fixture size | 27.3 MB |
| Generation time | about 22 seconds |

Repeated generation is covered by `test_generation_is_byte_identical`. The independent checker `validation/validate_evidence.py` passed, including generation-manifest checksums. It does not calculate KPI actuals or scores. Evidence-1 manifests remain in `fixtures/kinfield/history/`.

## Historical ingestion

Commands:

```text
python -m platform_intelligence replay --runtime %TEMP%\kinfield-bronze-v2
python -m platform_intelligence recover-activity --runtime %TEMP%\kinfield-bronze-v2
```

| Measure | Result |
| --- | --- |
| Replay manifests | 4,423 |
| Incomplete extractions | 0 |
| Replay runtime | 210 seconds |
| Bronze files | 19,254 |
| Bronze size | 45.8 MB |
| Recovery day | 2026-08-15 |
| Recovery availability | 2026-09-10T00:00:00Z |
| Recovery observation | 2026-08-15T23:59:59Z |

`extracted_at` for the historical replay is 16 Dec 2026. Recovery extraction uses the demonstration availability clock of 10 Sep 2026. The original 15 Aug activity file is absent. The recovered file is ingested separately. The 31 Aug excess-access workspace is listed as a skipped access extract.

## Analytical rebuild

Command: `python -m platform_intelligence build-analytics --bronze %TEMP%\kinfield-bronze-v2 --output %TEMP%\kinfield-analytics-v2`

Silver kept 19,997 activity rows after recovery and deduplication. Gold wrote 176 KPI-assessment rows, including the restated August assessment. The analytical output was 96 files and 15.9 MB.

## Regression

The pre-refinement baseline was 59 passed. After this phase the suite executed 66 tests, 66 passed, 0 failed, 0 skipped, and 0 unexecuted.
