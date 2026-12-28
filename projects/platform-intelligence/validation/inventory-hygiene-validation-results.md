# Inventory Hygiene validation results

Independent checks recomputed diagnostic populations from Silver evidence. They did not import the Gold diagnostic builder.

Command:

```text
python validation/validate_inventory_hygiene.py %TEMP%\kinfield-analytics-28g1
```

Result: passed for 8 assessments against `kinfield-evidence-3`, including original and restated 31 August.

## Reconciliation

| Assessment | Unused unused/eligible | Stale stale/eligible | Orphan orphan/assessed | Affected reports |
| --- | --- | --- | --- | ---: |
| 2026-06-30 original | 17/40 | 5/19 | 5/43 | 5 |
| 2026-07-31 original | 17/41 | 6/20 | 5/46 | 5 |
| 2026-08-31 original | insufficient; unused count blank | 1/22 | 5/48 | 0 |
| 2026-08-31 restated | 17/39 | 1/22 | 5/48 | 0 |
| 2026-09-30 original | 16/42 | 4/24 | 5/54 | 4 |
| 2026-10-31 original | 15/44 | 5/25 | 4/57 | 5 |
| 2026-11-30 original | 14/47 | 0/26 | 5/62 | 0 |
| 2026-12-15 original | 13/48 | 5/27 | 5/67 | 5 |

These diagnostic counts match the official KPI numerators and denominators. Affected report counts are not equal to stale model counts. Original August unused diagnostics remain insufficient. Restated August unused diagnostics are independently available.

Missing ownership was not classified as a confirmed orphan. Canonical evidence currently has no missing ownership rows.

## December matrices

All-inventory distinct counts:

| Item type | ≤30 | 31–60 | 61–90 | 91–180 | 181–365 | >365 | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Report | 7 | 6 | 4 | 7 | 19 | 3 | 46 |
| Semantic model | 2 | 1 | 2 | 4 | 5 | 14 | 28 |
| Total | 9 | 7 | 6 | 11 | 24 | 17 | 74 |

Unused-eligible distinct counts: 13 items, of which 7 are in `181–365 days` and 6 are older than 365 days.

## Boundary and ownership fixtures

Unit tests covered every age-bucket boundary, negative ages, mixed concurrent owners, approved service ownership, and missing ownership. Canonical Kinfield evidence now uses `kinfield-evidence-3`. Evidence-2 remains reproducible from `generation/history/kinfield-evidence-2/`.

## Live semantic model

The open Desktop instance is `PlatformIntelligence` on port 52544. Preview status could not attach to the PBIP folder (`HOST_UNAVAILABLE`). The live XMLA model already contained the diagnostic tables, including `DimModelWorkspace`, and was refreshed to evidence-3.

Live DAX matched the independent December counts and official actuals. Diagnostic usage, age, orphan, stale, and workspace filters left the official platform score unchanged at `71.51909423507041`.
