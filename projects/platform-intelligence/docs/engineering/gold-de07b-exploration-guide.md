# Gold DE-07B exploration guide

Executable SQL: `projects/platform-intelligence/sample-data/gold/examples/exploration.sql`.

Queries were executed against actual Gold v2 Parquet output.

| Query | Status | Rows | Seconds |
| --- | --- | --- | --- |
| 1. Historical inventory by workspace and artifact type | executed | 18 | 0.652 |
| 2. Exact and bounded inactivity distribution | executed | 7 | 0.417 |
| 3. Confirmed unused content | executed | 13 | 0.371 |
| 4. Unknown consumption evidence | executed | 39 | 0.335 |
| 5. Model consumption through multiple reports | executed | 18 | 0.405 |
| 6. Stale semantic models | executed | 5 | 0.323 |
| 7. Reports affected by stale models | executed | 5 | 0.373 |
| 8. Stale models without reports | executed | 2 | 0.298 |
| 9. Confirmed orphaned content | executed | 5 | 0.392 |
| 10. Approved non-person ownership | executed | 5 | 0.599 |
| 11. Workspace direct individual access | executed | 6 | 0.474 |
| 12. Personal workspace sharing | executed | 6 | 0.374 |
| 13. Workspace compliance reasons | executed | 17 | 0.34 |
| 14. Elevated access | executed | 18 | 0.403 |
| 15. External administrator authorization | executed | 2 | 0.399 |
| 16. Original versus restated assessment comparison | executed | 2 | 0.387 |
| 17. Candidate KPI results and evidence status | executed | 56 | 0.395 |
| 18. Legacy-to-v2 analytical differences are recorded in the reconciliation matrix. | executed | 6 | 0.346 |

Enterprise use cases include historical inventory, unused-content investigation, stale-model diagnostics, ownership accountability, access review, and candidate KPI monitoring. Those enterprise integrations do not exist in this phase.
