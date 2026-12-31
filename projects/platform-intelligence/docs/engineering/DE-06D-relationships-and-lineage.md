# DE-06D — Silver v2 relationships, dependencies, and lineage

Status: implemented for owner review. DE-06E has not begun.

## Objective

Connect standardized inventory, identity, access, report structure, and semantic model structure into a reusable relational intelligence layer. Observed facts, resolved references, parsed dependencies, derived relationships, and inferred relationships remain distinguishable.

## Starting point

- Repository: `niki-os/powerbi-portfolio`
- Branch: `feature/de-04.1`
- Starting commit: `85002e5de6008c3031161895f8c78f394f1d3c87`
- Worktree: `C:\Users\Niki2\AppData\Local\Temp\de04.1-continue`
- Primary checkout preserved: `C:\Users\Niki2\OneDrive\Documents\powerbi-portfolio`

DE-06C is recorded as accepted because the owner issued DE-06D.

## Scope

The approved catalog assigns six tables to DE-06D. The reconciled scope matrix is `de06d-evidence/scope-matrix.csv`.

- `report_model_binding`
- `relationship_edge`
- `expression_dependency`
- `unresolved_reference`
- `source_conflict`
- `workspace_capacity_assignment`

Cumulative implemented tables: 56 of 85.

## Architecture

```text
Existing Silver entities and observations
  -> Canonical identity resolution
  -> Historical reference selection
  -> Report-model binding
  -> Native reference resolution
  -> Expression dependency extraction
  -> Relationship edges
  -> Unresolved references and source conflicts
  -> Completeness and provenance
  -> Parquet
  -> DuckDB and repository publication
```

Implemented in this phase: identity reconciliation, binding resolution, field resolution, focused DAX and M dependency extraction, relationship edges, unresolved references, source conflicts, capacity assignment history, durable timing sidecar, DuckDB views, and fictional publication.

Future phases: DE-06E operational intelligence, DE-06F integration closeout, comprehensive expression parsing, XMLA, Get Pages, field consumption, and Gold cutover.

## Temporal persistence

Option A was implemented. The DE-06C timing sidecar is now durable, versioned as `silver-timing-1`, and listed in the output manifest. Observation contracts were not changed. Optional owner decision D-06D-01 remains available if a first-class catalog timing table is later required. See `silver-temporal-evidence-design.md`.

## Related documents

- `silver-temporal-evidence-design.md`
- `silver-canonical-identity-resolution.md`
- `silver-relationship-edge-implementation.md`
- `silver-report-model-binding-implementation.md`
- `silver-expression-dependency-strategy.md`
- `silver-lineage-completeness-and-conflicts.md`
- `silver-lineage-exploration-guide.md`
- `silver-lineage-publication-results.md`
- `DE-06D-validation-results.md`

## Readiness for DE-06E

DE-06E can begin after owner review. Remaining limitations include focused parser coverage, unpublished restricted expressions, missing metadata-baseline source observation time, hierarchy-level persistence, schema-only bookmarks, and enterprise security.
