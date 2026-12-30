# Metadata simulator requirements

Research date: 29 December 2026.

This document defines future simulator requirements. It does not change the current simulator or Kinfield evidence versions.

Related documents: [interface assessment](metadata-interface-assessment.md), [implementation plan](DE-04.1-implementation-plan.md).

## Required future capabilities

The fictional tenant-state simulator should later represent:

- Workspaces, reports, pages, visuals, semantic models, tables, columns, measures, relationships, calculation groups, partitions, data sources, security roles, and selected Fabric artifacts
- Scanner responses that honor `lineage`, `datasourceDetails`, `datasetSchema`, `datasetExpressions`, and `getArtifactUsers`
- Nested scanner schema, including `schemaRetrievalError` and `schemaMayNotBeUpToDate`
- Report definition parts for PBIR and PBIR-Legacy
- Semantic model definition parts for TMDL and TMSL
- Long-running definition operations
- Restricted, inaccessible, and incomplete definition retrieval

## Validation scenarios

| Scenario | Acquisition behavior validated |
| --- | --- |
| Multiple reports using one semantic model | Shared model identity and report bindings |
| Cross-workspace semantic model bindings | `datasetWorkspaceId` and later definition references |
| Duplicate report and model names | Stable identifiers rather than names |
| Renamed model objects | Name mutation with lineage-tag identity |
| Deleted objects | Snapshot deletion only after complete parent acquisition |
| Hidden pages and fields | Definition metadata beyond Get Pages |
| Calculated columns and tables | Definition expressions absent from scanner columns |
| Nested measure dependencies | Later DAX or XMLA dependency handling |
| Dynamic format strings | Definition or XMLA format metadata |
| Calculation groups | Definition-only model objects |
| Field parameters | Model and report parameter representation |
| Composite models | Upstream dataset lineage |
| Multiple storage modes | Partition and model storage metadata |
| Inaccessible report definitions | Restricted is not empty |
| Inaccessible semantic model definitions | Write-permission and access failures |
| Incomplete scanner metadata | `schemaRetrievalError` and missing subartifacts |
| Unsupported artifact types | Explicit unsupported outcomes |
| Conflicting source observations | Independent provenance |
| Definition changes | Hash-based change detection |
| Malformed or unsupported definition parts | Preserve raw parts and record parse failure later |
| Pagination and asynchronous operations | Continuation and long-running operations |
| Restricted XMLA access | Optional adapter failure isolation |
| Sensitive-looking fictional metadata | Redaction tests without employer data |

## Preservation rules

- Do not modify existing Kinfield evidence versions.
- Preserve reproducibility of current analytical and scoring results.
- New simulator fidelity belongs in a later evidence version after approval.
