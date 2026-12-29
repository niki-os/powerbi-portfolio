# Content inactivity validation results

Executed on 28 December 2026 against `kinfield-evidence-4` and unused definition `kinfield-unused-2`.

## Independent checks

- `python -m platform_intelligence validate-evidence` passed.
- `python validation/validate_analytics.py` independently recomputed 176 KPI-assessment combinations and passed.
- `python validation/validate_inventory_hygiene.py` passed for 8 assessments, including original and restated 31 August.
- `python validation/validate_scoring.py` passed 484 checks.
- `python -m pytest -q` passed 94 tests.

The independent unused recomputation uses the documented consumption operations and historical bindings. It does not import Gold diagnostic functions.

## Required cases

| Case | Result |
| --- | --- |
| Report views reset inactivity | Established finance report last consumption `ViewReport` on 15 December; exact inactivity 0 days |
| Downloads and exports reset inactivity | Aged 91 day report last consumption `DownloadReport` on 10 December; Aged 90 day report last consumption `ExportReport` on 20 November |
| Refresh does not reset inactivity | Platform background 3 last maintenance `RefreshDataset` on 15 December; no qualifying consumption; bounded at least 180 days; unused |
| Edit does not reset inactivity | Kinfield background report 3 last authoring edit on 11 December; no qualifying consumption; unused |
| Publishing and administration do not reset inactivity | `PublishToWebReport`, `ShareReport`, and `GetReportsAsAdmin` are classified outside consumption |
| Report consumption attributes the semantic model | Report views and exports attribute the historically bound model |
| Direct model consumption does not consume reports | Platform background 5 consumed by `AnalyzeInExcelDataset`; Kinfield background report 5 remains unused |
| Historical bindings | Rebound report attribution uses the snapshot on or before the event date |
| Duplicate events | Silver retains one row per event id; attribution keys are unique |
| Never consumed with complete lifetime evidence | Aged 89 day report and December unused report |
| Limited history | Items created before 1 April 2026 with no observed consumption are `At least 180 days`, not exact creation age |
| Missing August evidence | Original 31 August unused KPI remains insufficient; restated August is independently available |
| Unknown operations | `AnalyzedByExternalApplication` remains unclassified |
| Exact bucket boundaries | Unit tests cover 0, 30, 31, 90, 91, 365, and 366 |
| Assessment cutoffs | Original and restated August remain independently reproducible |
| Unused reconciliation | December unused diagnostics 13/48 match the official KPI |
| Matrix totals | December inventory 74; inactivity classifications sum to 74 |
| Unrelated KPI definitions | Stale, orphan, governance, refresh, reliability, and FinOps definitions unchanged |

## Live DAX

Live DAX was not executed. Preview status returned `HOST_UNAVAILABLE` because two Power BI Desktop instances had the report open (pids 2160 and 6856). No reload or query was attempted after that status.

## Performance

Evidence generation took about 27 seconds. Replay took about 224 seconds. Analytical rebuild took 272 seconds. The regression suite took 571 seconds.
