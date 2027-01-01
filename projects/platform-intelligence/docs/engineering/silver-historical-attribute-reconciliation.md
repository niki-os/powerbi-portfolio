# Historical attribute reconciliation

Eight assessment contexts were reconstructed from cutoff-specific Silver v2 transformations of isolated `kinfield-evidence-4` replay Bronze. Full-table filtering by replay persistence time is not sufficient, because historical supplementary observations are persisted at `2026-12-16T00:00:00Z` and the established replay eligibility rule treats those observations as historically available when source observation time does not exceed the cutoff.

A later evidence cutoff does not expand the business measurement period.

## Eight contexts

| Assessment | Version | Cutoff | Ownership effective | Lifecycle eligible | Freshness | Exceptions | Admins | Workloads | Expenditure periods | Events | Event-level model |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-06-30 | kinfield-assessment-1 | 2026-07-01T00:00:00Z | 46 | 76 | 28 | 9 | 1 | 23 | 12 | 6,099 | 6,095 |
| 2026-07-31 | kinfield-assessment-1 | 2026-08-01T00:00:00Z | 49 | 76 | 28 | 9 | 1 | 23 | 16 | 8,499 | 8,470 |
| 2026-08-31 | kinfield-assessment-1 | 2026-09-01T00:00:00Z | 53 | 74 | 28 | 9 | 1 | 23 | 20 | 10,531 | 10,502 |
| 2026-08-31 | kinfield-assessment-1-restated | 2026-09-16T00:00:00Z | 53 | 74 | 28 | 9 | 1 | 23 | 20 | 10,599 | 10,570 |
| 2026-09-30 | kinfield-assessment-1 | 2026-10-01T00:00:00Z | 59 | 74 | 28 | 9 | 1 | 23 | 24 | 12,899 | 12,870 |
| 2026-10-31 | kinfield-assessment-1 | 2026-11-01T00:00:00Z | 63 | 74 | 28 | 9 | 1 | 23 | 28 | 15,499 | 15,467 |
| 2026-11-30 | kinfield-assessment-1 | 2026-12-01T00:00:00Z | 71 | 73 | 28 | 9 | 1 | 23 | 32 | 18,298 | 18,264 |
| 2026-12-15 | kinfield-assessment-1 | 2026-12-16T00:00:00Z | 76 | 73 | 28 | 9 | 1 | 23 | 35 | 19,997 | 19,947 |

Ownership counts apply effective start and end to the assessment date. Lifecycle counts exclude content deleted on or before the assessment date. Expenditure counts include periods that start on or before the assessment date.

## Original and restated August

Original August selected 10,531 events. Restated August selected 10,599 events. The difference is the 68 recovered August 15 events. Ownership, lifecycle, freshness, exceptions, administrators, workloads, and expenditure periods are the same in both August contexts because the later cutoff recovers activity evidence rather than expanding the August measurement period.

## Identity versus business-value compatibility

Identity compatibility is not sufficient. Independent validation compared Bronze business values with Silver values for ownership status and kind, lifecycle timestamps, freshness flags and thresholds, typed exceptions, workspace-scoped administrators, workload placement, and expenditure period ends.

Matching restored values were confirmed for the historical populations listed above. Expected differences from legacy analytical assumptions remain in attribution coverage. Those differences are documented in `silver-historical-attribution-reconciliation.md`.

## Expected differences

- Historical freshness and workload sources did not supply effective dates. Silver retains null effective dates.
- Historical approved-admin evidence did not supply approval status or role scope.
- Historical ownership registry is sufficient without employment observations.
- Replay availability stamps supplementary observations at 2026-12-16. Cutoff reconstruction uses the established historical replay eligibility rule and then applies business effective dates.

## Unexplained differences

No material unexplained business-value differences remained in the restored supplementary attributes after independent Bronze-to-Silver comparison.
