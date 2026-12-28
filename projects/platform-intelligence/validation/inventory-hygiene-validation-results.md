# Inventory Hygiene validation results

Independent checks recomputed diagnostic populations from Silver evidence. They did not import the Gold diagnostic builder.

Command:

```text
python validation/validate_inventory_hygiene.py %TEMP%\kinfield-analytics-28g
```

Result: passed for 8 assessments, including original and restated 31 August.

## Reconciliation

| Assessment | Unused unused/eligible | Stale stale/eligible | Orphan orphan/assessed | Affected reports |
| --- | --- | --- | --- | ---: |
| 2026-06-30 original | 12/67 | 5/27 | 5/68 | 5 |
| 2026-07-31 original | 13/68 | 6/27 | 5/68 | 5 |
| 2026-08-31 original | insufficient; 0 eligible unused assigned | 1/27 | 5/67 | 0 |
| 2026-08-31 restated | 15/67 | 1/27 | 5/67 | 0 |
| 2026-09-30 original | 15/67 | 4/27 | 5/67 | 4 |
| 2026-10-31 original | 14/67 | 5/27 | 4/67 | 5 |
| 2026-11-30 original | 14/67 | 0/27 | 5/67 | 0 |
| 2026-12-15 original | 13/67 | 5/27 | 5/69 | 5 |

These diagnostic counts match the official KPI numerators and denominators. Affected report counts are not equal to stale model counts. Original August unused diagnostics remain insufficient. Restated August unused diagnostics are independently available.

Missing ownership was not classified as a confirmed orphan. Canonical evidence currently has no missing ownership rows.

## Boundary and ownership fixtures

Unit tests covered every age-bucket boundary, negative ages, mixed concurrent owners, approved service ownership, and missing ownership. Canonical Kinfield evidence was not changed.

## Live semantic model

Power BI Desktop had `hasUnsavedChanges: true`. The project was not reloaded. The live model still contained the previous 41 tables and did not contain the new diagnostic tables. Live DAX against the implemented diagnostic model was not run.

The currently loaded model still returned the December official platform score `72.07345046144953` and the official Inventory Hygiene actuals `0.19402985074626866`, `0.18518518518518517`, and `0.07246376811594203`.
