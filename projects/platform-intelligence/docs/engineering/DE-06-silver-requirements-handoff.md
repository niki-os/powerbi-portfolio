# DE-06 Silver requirements handoff

Silver must become a reusable operational intelligence layer. This document does not design final tables.

DE-05 Bronze handoff: consume evidence through [bronze-silver-input-contract.md](bronze-silver-input-contract.md). Do not depend on content-addressed paths. Do not infer completeness from missing files. XMLA remains optional future enrichment.

## Resource identity

Silver needs stable identities for tenant, capacity, workspace, Fabric item, report, semantic model, report page, visual, table, column, measure, relationship, partition, calculation group, calculation item, hierarchy, role, data source, gateway, user, group, and service principal.

## Historical identity

Preserve stable source identifiers and source-specific object identifiers. Names are not identities. Lineage tags, renames, deletion, recreation, cross-workspace references, duplicate names, observation timing, historical validity, and incomplete discovery must be representable.

## Source reconciliation

Use attribute-level source authority. Preserve independent observations and conflicting values. Consider observation recency, evidence availability, format-specific differences, missing versus empty semantics, and partial acquisition coverage. Do not implement last-write-wins.

Recommended considerations:

- Inventory identity is usually stronger from administrative or Scanner identifiers.
- Definition content is stronger for pages, visuals, expressions, and model object structure when the definition was successfully acquired.
- Scanner remains the tenant-wide fallback when a definition is unauthorized or unsupported.
- A definition is not always more authoritative than Scanner for names, descriptions, or availability.

## Structural metadata

Silver must support Scanner schema metadata, PBIR, PBIR-Legacy, TMDL, and TMSL through format-aware parsing, definition version handling, unknown property preservation, parser versioning, and structural validation.

## Relationships and dependencies

Distinguish directly acquired relationships from derived or inferred relationships. Required relationship types include workspace-to-item, report-to-model, report-to-page, page-to-visual, visual-to-field, model-to-table, table-to-column, table-to-measure, model relationships, partition-to-source, direct lineage, derived dependencies, DAX dependency evidence, Power Query dependency evidence, external dependencies, and unresolved references.

## Operational intelligence

Retain activity events, activity taxonomy, refresh history, refreshables, workspace access, artifact access, directory identities, group membership, licensing, capacity inventory, capacity telemetry, gateway inventory, gateway availability, incidents, governance policies, ownership, commercial expenditure, and other approved supplementary sources.

## Security and sensitivity

Restrict expression content, security definitions, and connection information. Separate authorized operational metadata from sanitized analytical metadata. Role definitions are not role membership. Effective access remains limited.

## Future extensibility

Accommodate optional XMLA runtime statistics, additional Fabric artifact metadata, future telemetry, additional source formats, and future derived intelligence without requiring XMLA connectivity or premature XMLA-specific structures.

## Outstanding decisions

DE-06A recorded proposed resolutions for owner review:

- Parser selection and versioning: format-aware parsers; TMDL as an optional adapter
- Historical object identity rules: deterministic tenant-scoped keys and parent-scoped subartifact names
- Attribute-level authority rules: machine-readable source authority matrix
- Unresolved references: dedicated `unresolved_reference` table

These proposals are not approved implementation until the owner reviews DE-06A.
