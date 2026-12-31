# DE-06C — Silver v2 deep structural metadata standardization

Status: implemented for owner review. DE-06D has not begun.

## Objective

Standardize acquired Scanner metadata and persisted native report and semantic model definitions into reusable Silver v2 structural datasets. Preserve original evidence, standardize consistently, and keep observed facts distinct from derived interpretations.

## Starting point

- Repository: `niki-os/powerbi-portfolio`
- Branch: `feature/de-04.1`
- Starting commit: `58f3a0872a5071820e161ef7558f9495e3746b8b`
- Worktree: `C:\Users\Niki2\AppData\Local\Temp\de04.1-continue`
- Primary checkout preserved: `C:\Users\Niki2\OneDrive\Documents\powerbi-portfolio`

DE-06B and DE-06B.1 are recorded as accepted because the owner issued DE-06C.

## Scope

The approved catalog assigns 29 tables to DE-06C. The reconciled scope matrix is `de06c-evidence/scope-matrix.csv`.

Deferred to DE-06D or later: `expression_dependency`, `relationship_edge`, `report_model_binding`, `source_conflict`, `unresolved_reference`, `workspace_capacity_assignment`.

Approved schemas remain compact. Page type, hierarchy levels, cultures, and identity-method columns are not physical columns in the approved contracts. Those facts are preserved in Bronze, parser outcomes, completeness records, and documentation.

## Architecture

```text
BronzeEvidenceReader
  -> definition and Scanner evidence
  -> PBIR / PBIR-Legacy / TMDL / TMSL / Scanner adapters
  -> standardized structural objects
  -> parent-scoped identity and source-preserving observations
  -> historical observations
  -> quality, completeness, and provenance
  -> ordinary Parquet and restricted Parquet
  -> DuckDB exploration and fictional repository publication
```

DE-06D remains responsible for generic lineage, cross-workspace binding resolution, and unresolved-reference tables.

## Evidence inventory

Verified against `kinfield-metadata-acquisition-1` manifests:

- 3 workspaces
- 13 reports
- 9 semantic models
- 11 unique complete report definitions with native parts
- 7 unique complete semantic model definitions with native parts
- 1 unauthorized report definition and 1 pending report definition
- Additional complete status payloads without native parts are retained as incomplete definitions, not empty definitions

## Implementation

Silver v2 now consumes `fabric.report_definition` and `fabric.semantic_model_definition` through `BronzeEvidenceReader`. Native format adapters produce a common intermediate representation. Structural tables use approved parent-scoped identity. Restricted expressions and data-source references are written to `current/restricted/`. Current-state views select complete parent definitions by source observation chronology and native format.

## Related documents

- `silver-report-structure-implementation.md`
- `silver-semantic-model-structure-implementation.md`
- `silver-native-definition-parser-strategy.md`
- `silver-structural-identity-and-history.md`
- `silver-structural-completeness-and-provenance.md`
- `silver-structural-exploration-guide.md`
- `silver-structural-publication-results.md`
- `DE-06C-validation-results.md`

## Readiness for DE-06D

DE-06D can begin after owner review. Remaining limitations include compact approved schemas, name-based fallback identity, unbound field references, TMDL subset coverage, unpublished restricted tables, and missing source observation time on the canonical metadata baseline.
