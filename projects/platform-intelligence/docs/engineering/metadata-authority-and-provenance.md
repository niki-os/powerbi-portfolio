# Metadata authority and provenance

Research date: 29 December 2026.

Overlapping sources must be preserved as independent observations. There is no blanket precedence rule. Original payloads remain the evidence of record.

Related documents: [matrix](deep-metadata-acquisition-matrix.md), [architecture implications](metadata-architecture-implications.md).

## Direct versus derived classification

| Class | Meaning | Example |
| --- | --- | --- |
| Direct API metadata | Explicitly returned by a documented API | Scanner report `datasetId` |
| Definition metadata | Explicitly represented in a retrieved definition | PBIR `page.json` display name |
| Parsed metadata | Deterministically extracted from a definition | Visual field binding from `visual.json` |
| Derived dependency | Calculated from expressions, bindings, or other metadata | Parsed DAX reference |
| Observed operational evidence | Demonstrated by recorded activity | Activity `ViewReport` |
| Inferred intelligence | Multi-source conclusion with uncertainty | Suspected unused field |

Parsed, derived, and inferred results must not be stored as if they were source facts.

## Dependency evidence classes

| Evidence | Authority | Confidence |
| --- | --- | --- |
| Scanner `upstreamDataflows` and `upstreamDatasets` | Microsoft-provided lineage | High when `lineage=true` and the scan completed |
| Report `datasetId` and `datasetWorkspaceId` | Explicit binding | High |
| Definition visual bindings | Explicit after parsing | High for supported formats; lower for custom or malformed visuals |
| Model relationship definitions | Explicit model metadata | High from definitions or XMLA; unresolved from scanner until schema is confirmed |
| XMLA `DISCOVER_CALC_DEPENDENCY` | Microsoft-provided calculation dependency | High on supported Premium models; incomplete for M dependencies |
| Parsed DAX or Power Query | Derived | Medium, parser-dependent |
| Name heuristics | Inferred | Low. Not authoritative |

## Attribute-level authority recommendations

| Attribute family | Preferred authority | Fallback | Conflict handling |
| --- | --- | --- | --- |
| Workspace current inventory, domain, tags, deleted state | `fabric.admin_workspaces` | Scanner workspace shell | Preserve both |
| Report and model inventory | Scanner | Admin reports and datasets | Preserve both |
| Report URL | Admin reports | None documented on scanner | Do not invent URLs |
| Report-to-model binding | Scanner `datasetId` and `datasetWorkspaceId` | Definition `definition.pbir` | Preserve both; definition can confirm rebinding |
| Page name, display name, order | Report definition | Get Pages if unattended access is validated | Definition wins for structure |
| Visuals, filters, bookmarks | Report definition | None | No API alternative |
| Table, column, measure names | Model definition when available | Scanner schema | Preserve both; names are mutable |
| Measure expressions | Model definition when available | Scanner `datasetExpressions` | Scanner has broader tenant reach without per-model write access |
| Calculated columns, partitions, calculation groups | Model definition | XMLA | Scanner is insufficient |
| Relationships | Model definition or XMLA | Scanner only as incomplete observation | Do not treat scanner `relationships` as complete |
| Roles | Model definition for complete security metadata | Scanner roles | Preserve both |
| Datasource connection metadata | Scanner `datasourceDetails` | Admin datasources | Credentials are out of scope |
| Artifact users | Scanner `getArtifactUsers` or admin item-user APIs | Workspace roles are not a substitute | Preserve both |
| Sensitivity labels | Scanner or admin inventory | Not definition APIs | Definition retrieval omits labels |
| Activity and refresh | Existing operational sources | None | Not definition references |
| Identity | Graph | Scanner display values | Graph does not prove ownership |

## Historical evidence and conflicts

Observations can disagree because of timing, incomplete scans, unsupported models, or permission differences. Silver must later retain source, acquisition time, effective time, completeness, and payload hash. A later source must not silently overwrite an earlier source.

Missing schema after a successful scan with `datasetSchema=true` is incomplete metadata, not an empty model. `schemaRetrievalError` is the documented reason field.

Rename handling requires stable identifiers where they exist. Table, column, and measure names are not stable identifiers. Definition lineage tags are the preferred later identity for model objects.

## What must be preserved now for later derivation

Even though parsing is out of scope for this phase, later derivation requires:

- Original scanner payloads, including expressions and schema error fields
- Original definition parts and encoding metadata
- Request flags and tenant-setting assumptions
- Source-specific completeness
- Content hashes

This phase does not implement parsers or dependency graphs.
