# DE-06 implementation plan

Status: DE-06A architecture approved. DE-06B, DE-06B.1, and DE-06C accepted. DE-06D implemented for owner review. DE-06E has not begun.

## Sequence adjustment

The working breakdown remains valid. One adjustment is recommended: implement shared infrastructure and identity in DE-06B before any structural parser work. Relationship resolution in DE-06D may emit unresolved references when later evidence is missing. DE-06F remains integration and publication closeout.

## DE-06B — Core inventory and identity

Objectives: Bronze reader adapter, identity tables, inventory observations, directory principals, workspace roles, artifact permissions, lineage, completeness, Parquet writer.

Tables: tenant, capacity, workspace, artifact, report, semantic model, directory principal, membership, unresolved principal, workspace roles, artifact permissions, evidence lineage, completeness, transformation run.

Dependencies: approved DE-06A contracts and Bronze reader.

Validation: identity uniqueness, observation lineage, completeness propagation, Gold compatibility views for inventory.

Samples: actual CSV rows for implemented tables.

## DE-06C — Deep structural metadata

Objectives: format-aware parsing of Scanner, PBIR, PBIR-Legacy, TMDL, and TMSL subsets.

Tables: report and model definition observations, pages, visuals, filters, sorts, bookmarks, model tables, columns, measures, relationships, partitions, expressions, roles, data sources, parser outcomes.

Dependencies: DE-06B identity.

Validation: parser outcomes, unresolved constructs, restricted expression separation.

## DE-06D — Relationships and lineage

Objectives: bindings, generic edges, unresolved references, expression dependencies, source conflicts.

Dependencies: DE-06B and DE-06C.

Validation: cross-workspace binding, unresolved references, conflict preservation.

## DE-06E — Operational intelligence

Objectives: activity classification migration, refresh, gateways, capacity, licensing, ownership, governance, incidents.

Dependencies: DE-06B. Historical bindings from DE-06D for indirect attribution.

Validation: taxonomy compatibility with `kinfield-activity-ops-1`, missing-evidence semantics.

Status: implemented for owner review. 28 assigned tables implemented. `legacy_silver_compat_map` remains DE-06F.

## DE-06F — Integration, validation, and publication

Objectives: integrated processing, historical reconciliation, independent validation, complete CSV samples, closeout.

Dependencies: DE-06B through DE-06E.

Validation: evidence-4 compatibility, metadata baseline structural checks, sample relational consistency.

## Shared infrastructure first

DE-06B must deliver the reader adapter, key helpers, observation envelope, lineage, completeness, Parquet writer, and transformation ledger before later domains.

## Risks

- Parser limitations for TMDL and DAX
- Subartifact rename continuity
- Gold compatibility drift
- Restricted metadata leakage
- Incomplete evidence misread as deletion

## Decisions requiring approval before DE-06B

The owner approved D-06A-01 through D-06A-10. DE-06B and DE-06B.1 recorded that approval and implemented the assigned tables. DE-06C implemented the assigned structural tables. DE-06D implemented the assigned relationship tables. DE-06E must wait for owner review of DE-06D.
