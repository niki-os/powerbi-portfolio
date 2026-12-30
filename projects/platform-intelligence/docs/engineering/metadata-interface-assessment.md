# Metadata interface assessment

Research date: 29 December 2026.

This assessment covers Scanner API, Power BI REST, Fabric REST, XMLA, Graph, and other supported interfaces. Attribute-level detail is in the [acquisition matrix](deep-metadata-acquisition-matrix.md). Authentication detail is in [metadata-authentication-and-access.md](metadata-authentication-and-access.md).

No live tenant calls were made.

## Scanner API

Documented flow:

1. `GET /v1.0/myorg/admin/workspaces/modified`
2. `POST /v1.0/myorg/admin/workspaces/getInfo`
3. `GET /v1.0/myorg/admin/workspaces/scanStatus/{scanId}`
4. `GET /v1.0/myorg/admin/workspaces/scanResult/{scanId}`

Sources: [PostWorkspaceInfo](https://learn.microsoft.com/en-us/rest/api/power-bi/admin/workspace-info-post-workspace-info), [GetScanResult](https://learn.microsoft.com/en-us/rest/api/power-bi/admin/workspace-info-get-scan-result), [setup](https://learn.microsoft.com/en-us/fabric/admin/metadata-scanning-setup), [run guide](https://learn.microsoft.com/en-us/fabric/governance/metadata-scanning-run).

| Flag | Currently requested by DE-04 | Legacy `sources.json` | Simulator honors flag | Bronze would preserve if returned |
| --- | --- | --- | --- | --- |
| `lineage` | No | false | No | Yes |
| `datasourceDetails` | No | true | No | Yes |
| `datasetSchema` | No | false | No | Yes |
| `datasetExpressions` | No | false | No | Yes |
| `getArtifactUsers` | No | true | No | Yes |

DE-04 omission is in `src/platform_intelligence/ingest.py` (`_execute_scanner` sends an empty query). Catalog-2 documents the flags in purpose text but does not define executable query parameters. Legacy extraction in `extract.py` still reads `scan_query`.

Scanner does not provide full semantic model definitions. It provides inventory plus optional subartifact metadata. Nested tables, columns, measures, and expressions are absent from the current simulator and from current Silver projections.

Historical Kinfield evidence remains the official analytical baseline. This phase did not regenerate evidence. Replay compatibility must be preserved when scanner flags later change, by creating a new evidence version rather than rewriting evidence-4.

## Power BI REST

Admin reports and datasets add URLs, refreshability, and other inventory fields. They are cataloged and not currently extracted. Get Pages In Group adds only page name, display name, and order. Refresh history is already implemented and resource-scoped. Deployment pipeline listing is caller-scoped and has unresolved service principal support.

Get Pages does not replace report definitions.

## Fabric REST

Admin workspaces already provide domain assignment, tags, type, and deleted state. Admin domains are documented, service-principal capable, and not cataloged.

Get Report Definition and Get Semantic Model Definition support service principals, long-running operations, and InlineBase64 parts. Report formats are PBIR or PBIR-Legacy. Semantic model formats are TMDL or TMSL. Both require read and write permissions. Sensitivity labels are excluded from definitions.

Get Item Definition support depends on item type. Admin visibility does not imply definition retrievability. Dataflow item APIs are limited. Scorecard is unsupported for item APIs.

## XMLA

XMLA is a documented semantic model interface for Premium, PPU, and Embedded workspaces. Read-only is the default endpoint setting. Service principal connection is documented. Some model types are unsupported, including live connections to Analysis Services or another Power BI model, push datasets, and Excel workbook models.

Relevant metadata includes TMSCHEMA rowsets and `DISCOVER_CALC_DEPENDENCY`. `DISCOVER_CALC_DEPENDENCY` does not include M dependencies for enhanced-metadata models.

Python has no native first-party XMLA client equivalent to the HTTP transport. Practical options are ADOMD.NET or TOM through .NET, or a separately deployed adapter. XMLA should not be forced into the existing HTTP `send` boundary.

Recommendation: optional separately deployable adapter. Not core. Not implemented in this phase.

## Microsoft Graph

Graph remains necessary for identity resolution, group membership, service principal identification, and licensing. It should not expand into unrelated personal data. Graph v1.0 direct group members omit service principals, which remains an existing gap.

## Other supported interfaces

Capacity Metrics app exports and Real-Time hub capacity events remain external telemetry intake. They are not substitutes for metadata scanning. Unsupported internal endpoints and reverse-engineered browser calls are excluded.

## Incremental coverage beyond current Scanner acquisition

| Interface | Incremental coverage |
| --- | --- |
| Scanner flags | Schema, expressions, lineage, datasources, artifact users |
| Admin reports and datasets | URLs, refreshability, additional inventory fields |
| Get Pages In Group | Page name, display name, order only |
| Report definitions | Pages, visuals, filters, bookmarks, bindings |
| Semantic model definitions | Full model objects, partitions, calculation groups, security definitions |
| XMLA | DMV and TOM enrichment, including calculation dependencies |
| Admin domains | Domain inventory |
| Graph | Identity resolution already partly implemented |
