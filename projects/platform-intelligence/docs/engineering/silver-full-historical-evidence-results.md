# Silver full historical evidence results

Baseline: `kinfield-evidence-4`. Bronze runtime reused after integrity verification: 5,133 observations.

## Processing path

Evidence preparation, Bronze replay, integrity verification, `BronzeEvidenceReader`, Silver v2 transformation, relational temporal evidence, Parquet persistence, DuckDB consumption, and independent validation.

## Counts

| Population | Count | Grain note |
| --- | --- | --- |
| Canonical source activity events before recovery | 19,932 | Generate/validate-evidence |
| Silver v2 activity events after recovery | 19,997 | Includes recovered August 15 events |
| Refresh records | 2,881 | Matches source refresh identities |
| Inventory snapshots | 44 | Replay snapshots |
| Legacy Bronze manifests | 4,423 | Replay manifests |
| Workspace observations | 2,112 | Power BI and Fabric observations |
| Report observations / bindings | 2,740 | Includes reports with missing model identifiers |
| Gateway intervals | 12,432 | Matches legacy interval grain |
| Capacity observations | 24,480 | Matches legacy capacity hours |
| License assignment rows | 528 | Complete-empty users are not assignment rows |
| Incident observations | 20 | One observation per historical incident |
| Ownership records | 78 | Matches legacy ownership |
| Temporal evidence rows | 5,133 | One per observation |
| Unresolved references | 1,370 | Missing report model identifiers |

Historical replay does not include report or semantic-model definitions. Those tables remain empty on this baseline and are documented rather than dropped silently.

## Assessment reconstruction

| Assessment | Cutoff | Observations | Activity | August 15 events | Access roles |
| --- | --- | --- | --- | --- | --- |
| 2026-06-30 | 2026-07-01T00:00:00Z | 1,621 | 6,099 | 0 | 714 |
| 2026-07-31 | 2026-08-01T00:00:00Z | 2,193 | 8,499 | 0 | 981 |
| 2026-08-31 original | 2026-09-01T00:00:00Z | 2,761 | 10,531 | 0 | 1,244 |
| 2026-08-31 restated | 2026-09-16T00:00:00Z | 2,978 | 10,599 | 68 | 1,353 |
| 2026-09-30 | 2026-10-01T00:00:00Z | 3,335 | 12,899 | 68 | 1,494 |
| 2026-10-31 | 2026-11-01T00:00:00Z | 3,942 | 15,499 | 68 | 1,729 |
| 2026-11-30 | 2026-12-01T00:00:00Z | 4,549 | 18,298 | 68 | 1,964 |
| 2026-12-15 | 2026-12-16T00:00:00Z | 5,133 | 19,997 | 68 | 2,189 |

The original August assessment remains reproducible after recovery. No official KPI or scoring results were calculated from Silver v2.
