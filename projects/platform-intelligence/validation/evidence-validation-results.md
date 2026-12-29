# Evidence validation results

Executed on 28 December 2026 with Python 3.12 from `projects/platform-intelligence`.

## Generation

Command: `python -m generation.generate_evidence`

| Measure | Result |
| --- | --- |
| Generator version | `kinfield-evidence-3` |
| Previous generator version | `kinfield-evidence-2` |
| Canonical activity events | 19,932 |
| Recovered 15 Aug activity events | 68 |
| Refresh attempts | 2,881 |
| Weekly, assessment, and December snapshots | 44 |
| Workspaces | 24 |
| Reports on 15 Dec | 46 |
| Semantic models | 28 |
| People | 18 |
| Gateway intervals | 12,432 |
| Ownership rows | 78 |
| Lifecycle rows | 76 |
| Fixture files | 630 |

The independent checker `validation/validate_evidence.py` passed, including generation-manifest checksums, activity after creation, views after the first observable snapshot, and all six December age buckets. It does not calculate KPI actuals or scores. Evidence-1 and evidence-2 manifests remain in `fixtures/kinfield/history/`. The evidence-2 generator snapshot remains in `generation/history/kinfield-evidence-2/`.

## Historical ingestion

Commands:

```text
python -m platform_intelligence replay --runtime %TEMP%\kinfield-bronze-v3
python -m platform_intelligence recover-activity --runtime %TEMP%\kinfield-bronze-v3
```

| Measure | Result |
| --- | --- |
| Replay manifests | 4,423 |
| Incomplete extractions | 0 |
| Recovery day | 2026-08-15 |
| Recovery availability | 2026-09-10T00:00:00Z |
| Recovery observation | 2026-08-15T23:59:59Z |

The original 15 Aug activity file is absent. The recovered file is ingested separately. The 31 Aug excess-access workspace is listed as a skipped access extract.

## Analytical rebuild

Command: `python -m platform_intelligence build-analytics --bronze %TEMP%\kinfield-bronze-v3 --output %TEMP%\kinfield-analytics-28g1`

Silver kept 19,997 activity rows after recovery and deduplication. Gold wrote 176 KPI-assessment rows, including the restated August assessment. Analytical rebuild elapsed time was 257 seconds.

## Regression

The full suite executed 93 tests, 93 passed, 0 failed, 0 skipped, in 818.77 seconds.
