# Scanner metadata contract

Research and implementation date: 29 December 2026. No live Microsoft endpoint was contacted during DE-04.1B.

## Endpoints

| Operation | Method | Path | Success |
| --- | --- | --- | --- |
| Get Modified Workspaces | GET | `/v1.0/myorg/admin/workspaces/modified` | 200 |
| Post WorkspaceInfo | POST | `/v1.0/myorg/admin/workspaces/getInfo` | 202 |
| Get Scan Status | GET | `/v1.0/myorg/admin/workspaces/scanStatus/{scanId}` | 200 |
| Get Scan Result | GET | `/v1.0/myorg/admin/workspaces/scanResult/{scanId}` | 200 |

Sources:

- https://learn.microsoft.com/en-us/rest/api/power-bi/admin/workspace-info-get-modified-workspaces
- https://learn.microsoft.com/en-us/rest/api/power-bi/admin/workspace-info-post-workspace-info
- https://learn.microsoft.com/en-us/rest/api/power-bi/admin/workspace-info-get-scan-status
- https://learn.microsoft.com/en-us/rest/api/power-bi/admin/workspace-info-get-scan-result
- https://learn.microsoft.com/en-us/fabric/admin/metadata-scanning-setup
- https://learn.microsoft.com/en-us/fabric/governance/metadata-scanning-run

## Request parameters

`getInfo` query parameters implemented by this phase:

- `lineage`
- `datasourceDetails`
- `datasetSchema`
- `datasetExpressions`
- `getArtifactUsers`

The engine sends explicit `True` or `False` values, matching the Microsoft request example casing. The body remains `{ "workspaces": [ ... ] }` with 1 to 100 workspace identifiers. Flags are not placed in the body.

Documented limits retained by the existing engine: batches of at most 100 workspaces, 500 getInfo or scanResult requests per hour, 16 simultaneous scans, scanStatus 10,000 per hour, and scan-result retention of 24 hours.

## Tenant prerequisites

Documented prerequisites include:

- Service principal or Fabric administrator access to read-only admin APIs.
- The application must not have admin-consent-required Power BI permissions.
- `Enhance admin APIs responses with detailed metadata` for schema metadata.
- `Enhance admin APIs responses with DAX and mashup expressions`, which can be enabled only when detailed metadata is enabled.

Tenant-settings acquisition is not a hard dependency of scanner execution. A missing response property is not treated as proof that a specific tenant setting is disabled.

## Documented response structures

Scan results contain workspace objects and nested artifact collections. Documented dataset fields used by this phase include tables, columns, measures, expressions, roles, datasource usages, upstream dataflows, upstream datasets, `schemaRetrievalError`, and `schemaMayNotBeUpToDate`. Documented column fields include name, data type, hidden status, format string, and data category. Calculated column expressions and `sourceColumn` are not documented Scanner column properties and are not fabricated.

Artifact users are returned only when `getArtifactUsers` is requested. Workspace users and artifact users remain separate collections.

## Uncertain metadata

Scanner examples can include `relationships`, but the Relationship object is not fully defined in the API reference. Returned relationship properties are preserved. They are not given a canonical schema and are not used as a downstream analytical contract.

## Simulator conventions

Where Microsoft documentation does not specify omission behavior, the simulator uses these conventions and does not present them as confirmed Microsoft behavior:

- An omitted flag is treated as disabled.
- A false flag omits the corresponding nested collection.
- If the fictional detailed-metadata setting is disabled, schema nests are omitted.
- If the fictional expression setting is disabled, expression text is omitted while schema may remain.
- `simulatorUnknownProperty` is a test extension, not a Microsoft property.
