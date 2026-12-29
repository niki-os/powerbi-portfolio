# Inventory Hygiene validation results

Independent checks recomputed diagnostic populations from Silver evidence. They did not import the Gold diagnostic builder.

Command:

```text
python validation/validate_inventory_hygiene.py %TEMP%\kinfield-analytics-28g2
```

Result: passed for 8 assessments against `kinfield-evidence-4`, including original and restated 31 August.

## Reconciliation

| Assessment | Unused unused/eligible | Stale stale/eligible | Orphan orphan/assessed |
| --- | --- | --- | --- |
| 2026-06-30 original | 19/40 | 5/19 | 5/43 |
| 2026-07-31 original | 19/41 | 6/20 | 5/46 |
| 2026-08-31 original | insufficient; unused count blank | 1/22 | 5/48 |
| 2026-08-31 restated | 17/39 | 1/22 | 5/48 |
| 2026-09-30 original | 19/42 | 4/24 | 5/54 |
| 2026-10-31 original | 18/44 | 5/25 | 4/57 |
| 2026-11-30 original | 16/47 | 0/26 | 5/62 |
| 2026-12-15 original | 13/48 | 5/27 | 5/67 |

These diagnostic counts match the official KPI numerators and denominators. Original August unused diagnostics remain insufficient. Restated August unused diagnostics are independently available.

## December inactivity matrix

| Item type | ≤30 | 31–60 | 61–90 | 91–180 | 181–365 | At least 180 | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Report | 30 | 5 | 2 | 2 | 2 | 5 | 46 |
| Semantic model | 18 | 0 | 2 | 1 | 0 | 7 | 28 |
| Total | 48 | 5 | 4 | 3 | 2 | 12 | 74 |

Creation-age buckets remain available and are no longer the inactivity grouping.

## Live semantic model

Live DAX was not executed for this correction. Preview status found two Desktop instances with the report open.
