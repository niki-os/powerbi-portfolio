# Silver lineage exploration guide

Status: DE-06D. Queries were executed against actual transformed fictional evidence. Results: `de06d-evidence/sql-results.json`.

Connect DuckDB to `runtime/silver-v2/kinfield-metadata-acquisition-1/silver-schema-0/current/tables` or the isolated lineage runtime. Timing is available through `observation_timing`.

## Required queries

1. All reports and resolved semantic models: `current_report_model_bindings`
2. Cross-workspace bindings: `cross_workspace_bindings`
3. Reports sharing Model 1: filter `model_id = 'a16f2a97-234f-0c76-a330-baca31659b4d'`
4. Visuals referencing `Sales.Revenue`
5. Model objects referenced by Sales Performance `ec6c7718-2445-b9e6-1172-c328b7acc143`
6. Direct dependencies of Gross Profit
7. Measures depending on `Sales[Amount]`
8. Bounded transitive dependents of `Sales[Amount]`
9. Known reports referencing Revenue
10. Unresolved visual field references. The metadata baseline currently has none; the lineage fixture preserves incomplete and stale references.
11. Unresolved report-model bindings
12. Source conflicts
13. Workspace capacity placement, including cutoff `2026-12-12T00:00:00Z` on the lineage fixture
14. Historical binding comparison
15. Relationship provenance
16. Relationship completeness
17. Canonical versus observation counts
18. Cycle-safe recursive traversal on the lineage fixture, depth limit 6

Executed row counts are recorded in `de06d-evidence/sql-results.json`. Hypothetical SQL is not treated as validation.

## End-to-end walkthrough

Workspace `3152c861-3637-3245-b441-7dcc35ff534e`  
→ Sales Performance report `ec6c7718-2445-b9e6-1172-c328b7acc143` / `f0c654eb28515a55c34fdda553b83c495c67c671985eae1a38b5297065df579c`  
→ page `salespage000000000001` / `3d96edb1dfb3906ec98d14b61dcdc43bd999497474c05f39180fdc6cbe454eb7`  
→ visual `cardrevenue000000001` / `1ec1f4339449ceacdaf8eabcff291051b27ccd4c2165b29822dfcd4007ab87da`  
→ field `Sales.Revenue` resolved  
→ Model 1 binding `a16f2a97-234f-0c76-a330-baca31659b4d`  
→ measure Revenue `6b2e45a32a75c6fa458fc323c6e3561bb21dac9893328f25a4b3aaaf78aad5b7`  
→ restricted expression observation `obs-9d7032704f846506c8b397a752d17b24`  
→ parsed dependency `Sales[Amount]`  
→ column Amount `ae77d404c281ab688ce9db5bf0bca7712fd46806e324aa416ee7fce0f35b6548`

Evidence: `de06d-evidence/walkthrough.json`.

Reverse traversal: Amount → known dependent measures Revenue and Cost → known referencing visuals → known affected reports. Direct and transitive results remain distinct.

## Additional walkthroughs

### A. Cross-workspace reuse

Operational Performance `8c3a31a8-d63c-6c55-53f0-0cc6a5c14030` and Sales Performance `ec6c7718-2445-b9e6-1172-c328b7acc143` resolve to the same Model 1 identity.

### B. Measure dependency chain

Gross Profit depends on `[Revenue]` and `[Cost]`. Revenue and Cost depend on `Sales[Amount]`. These expressions were acquired; they were not invented.

### C. Capacity history

Lineage fixture workspace A is assigned Capacity 1 at T1 and Capacity 2 at T3. Cutoff `2026-12-12` still shows Capacity 1.

### D. Incomplete lineage

Report `0692b304-977c-03e5-40ba-71e6d9b1c399` has a missing model identifier. Calculation items reference `[Year-over-Year Change]` without a resolved measure. Consumers cannot treat missing known dependencies as proof of no dependency.
