# Silver preliminary performance baseline

Local Windows worktree measurements. These are not enterprise-scale claims.

| Population | Observations | Payloads | Transform seconds |
| --- | --- | --- | --- |
| Metadata | 122 | 87 | 3.925 |
| Operational validation | 47 | 43 | 1.688 |
| Historical analytical | 5,133 | 1,407 | 49.307 |

Historical DuckDB `COUNT(*)` over activity events: 17.1652 seconds including view construction.

Historical runtime storage: 21,571,635 bytes. Restricted historical storage: 7,179 bytes. Publication storage: 5,828,368 bytes.

Stage-level timings beyond total transformation were not separately instrumented. DE-10 should remeasure enumeration, attribution, persistence, and DuckDB initialization on the full historical population.

Evidence: `de06f-evidence/performance.json`.
