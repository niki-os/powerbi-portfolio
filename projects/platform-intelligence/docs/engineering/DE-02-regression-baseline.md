# DE-02 regression baseline

Baseline date: 29 December 2026.  
Baseline commit: `d7b73ef13177adc2af6bf177d39ccb9f7f1b652c`.  
Evidence version: `kinfield-evidence-4`.

This baseline was executed in an isolated Git worktree so unrelated working-tree changes in the primary checkout were not discarded, overwritten, stashed, or committed.

## Isolation

| Item | Value |
| --- | --- |
| Worktree | `C:\Users\Niki2\AppData\Local\Temp\de02-baseline-d7b73ef` |
| Worktree HEAD | `d7b73ef13177adc2af6bf177d39ccb9f7f1b652c` |
| Runtime Bronze | `C:\Users\Niki2\AppData\Local\Temp\de02-baseline-runtime` |
| Analytics output | `C:\Users\Niki2\AppData\Local\Temp\de02-baseline-analytics` |
| Python | Primary checkout `.venv`, with `PYTHONPATH` pointing at the worktree `src`, `validation`, and project root |
| Evidence generation | Regenerated in the worktree from the committed generator. Kinfield API fixtures are gitignored, so the worktree did not reuse a previous `%TEMP%` runtime |
| Expected contracts | Worktree copies of committed `validation/expected_analytics.json` and `validation/expected_scoring.json` |
| Primary checkout | Left dirty with unrelated report, model, trading, executive-sales, and expected-contract edits |

The DE-01 failures were environmental or dirty-tree failures:

- Inventory Hygiene validation depended on stale `%TEMP%\kinfield-bronze-v2`.
- Export precision validation depended on a dirty `validation/expected_scoring.json`.

This baseline did not use those paths or the dirty expected-contract files.

## Commands

Executed from the worktree project directory:

```text
python -m platform_intelligence generate
python -m platform_intelligence validate-evidence
python -m platform_intelligence replay --runtime C:\Users\Niki2\AppData\Local\Temp\de02-baseline-runtime
python -m platform_intelligence recover-activity --runtime C:\Users\Niki2\AppData\Local\Temp\de02-baseline-runtime
python -m platform_intelligence build-analytics --bronze C:\Users\Niki2\AppData\Local\Temp\de02-baseline-runtime --output C:\Users\Niki2\AppData\Local\Temp\de02-baseline-analytics
python -m platform_intelligence run-assessments --output C:\Users\Niki2\AppData\Local\Temp\de02-baseline-analytics
python validation\validate_analytics.py C:\Users\Niki2\AppData\Local\Temp\de02-baseline-analytics
python validation\validate_inventory_hygiene.py C:\Users\Niki2\AppData\Local\Temp\de02-baseline-analytics
python validation\validate_scoring.py C:\Users\Niki2\AppData\Local\Temp\de02-baseline-analytics
```

December official platform score was read from isolated `gold/FactAssessmentPlatform.csv` for `assessment_date=2026-12-15` and `assessment_version=kinfield-assessment-1`.

## Results

| Step | Result |
| --- | --- |
| Generate | `activity=19932 refreshes=2881 snapshots=44` |
| Validate evidence | Passed. Checksums matched the committed generation manifest |
| Replay | `manifests=4423 incomplete=0 snapshots=44 extracted_at=2026-12-16T00:00:00+00:00` |
| Recover activity | Day `2026-08-15` recovered, status complete |
| Build analytics | `silver_activity=19997 kpi_rows=176` |
| Run assessments | `kpi_scores=176 subjects=48 platforms=8 critical=32 opportunities=171` |
| Independent analytics validation | Passed for 176 KPI-assessment combinations |
| Independent Inventory Hygiene validation | Passed for 8 assessments |
| Independent scoring validation | Passed, 484 checks |
| December official platform score | `71.64272297979521` |

The reported DE-01 December score was verified. Expected values were not changed to force a pass.

## Isolated pytest

Worktree `validation/expected_scoring.json` hash matched HEAD after the scoring validator ran: `156d6f01014da36313cbb0d23fb8be6ce010bde9`.

| Suite | Result |
| --- | --- |
| Worktree `tests/unit` | 34 passed |
| `test_canonical_diagnostics_reconcile` with `KINFIELD_BRONZE=de02-baseline-runtime` | Passed |
| `test_scoring_configuration_export_and_precision` against committed expected scoring | Passed |

The two DE-01 failures did not reproduce against the isolated committed baseline.

## Unresolved committed regressions

None observed in the isolated pipeline, independent validators, or the two previously failing tests.

## Limitations

- This is a simulated demonstration baseline, not a live tenant test.
- `validate_scoring.py` rewrites expected scoring files. That rewrite occurred only in the isolated worktree.
- Full default pytest in the primary checkout can still fail if it uses stale `%TEMP%` runtimes or dirty expected-contract files.
- DE-02 catalog tests were run in the primary checkout after the catalog was added. They do not change executable ingestion behavior.
