# Silver legacy-to-v2 reconciliation results

Comparison used the same `kinfield-evidence-4` historical evidence. Gold remains on legacy Silver.

## Identity reconciliation

| Comparison | Legacy | Silver v2 | Matching | Missing from v2 | Additional in v2 |
| --- | --- | --- | --- | --- | --- |
| Activity native identities | 19,997 | 19,997 | 19,997 | 0 | 0 |
| Refresh request identities | 2,881 | 2,881 | 2,881 | 0 | 0 |
| Workspace identities | 24 | 24 | 24 | 0 | 0 |
| Report identities | 48 | 48 | 48 | 0 | 0 |
| Semantic model identities | 28 | 28 | 28 | 0 | 0 |

## Expected grain differences

| Concept | Legacy rows | Silver v2 rows | Explanation |
| --- | --- | --- | --- |
| Workspace snapshots vs observations | 1,056 | 2,112 | Silver v2 retains Power BI and Fabric observations |
| Access assignments | 3,599 | 2,189 roles + 1,418 permissions | Legacy combines role and item access |
| License details | 792 | 528 | Legacy stored 264 complete-empty placeholder rows with null SKU |
| Capacity hours | 24,480 | 24,480 | Same source grain |
| Gateway intervals | 12,432 | 12,432 | Same source grain |
| Incidents | 20 | 20 identities and 20 observations | Status moved to observation history |
| Ownership | 78 | 78 | Same grain |

No unexplained identity discrepancies remain. Migration blockers are Gold cutover, D-07-LIC-01, and documented acquisition limitations rather than missing Silver identity coverage.
