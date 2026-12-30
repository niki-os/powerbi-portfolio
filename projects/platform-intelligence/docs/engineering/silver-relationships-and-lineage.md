# Silver relationships and lineage

Status: proposed DE-06A design.

## Recommended model

Use domain-specific bridge tables for high-integrity operational relationships, plus a generic `relationship_edge` table for extensible and derived relationships.

Domain-specific tables:

- `workspace_capacity_assignment`
- `report_model_binding`
- `report_visual_field_reference`
- `model_relationship`
- `workspace_role_assignment`
- `artifact_permission_assignment`
- `ownership_assignment`
- `expression_dependency`

Generic table:

- `relationship_edge` for upstream artifacts, derived dependencies, and future XMLA evidence

Unresolved targets are stored in `unresolved_reference`.

## Evidence types

1. Direct source-reported relationships
2. Native definition references
3. Resolved references
4. Deterministically derived relationships
5. Parsed expression dependencies
6. Inferred or uncertain relationships
7. Unresolved relationships

Each relationship retains source, target or unresolved reference, type, direction, evidence type, evidence reference, historical context, resolution status, derivation method, and derivation version. Arbitrary numeric confidence scores are not used.

## Cross-workspace bindings

POC 4 resolved the fictional Operational Performance report `8c3a31a8-d63c-6c55-53f0-0cc6a5c14030` in workspace `c7b24231-a67a-37f8-b7ae-73792043a613` to shared model `a16f2a97-234f-0c76-a330-baca31659b4d` in workspace `3152c861-3637-3245-b441-7dcc35ff534e`. Report and model workspace identifiers are stored independently.

## Traversal

Initial implementation can use relational tables and DuckDB recursive SQL. A graph database is not required for DE-06. Traversal must preserve unresolved references, cycles, and historical cutoffs.

## Expression dependencies

Distinguish explicit native references, source-reported dependencies, parsed DAX references, parsed Power Query references, external data source references, dynamic references, and unresolved references. Naive string matching is not proof of a dependency.

XMLA can later contribute additional dependency evidence through the same relationship contract.
