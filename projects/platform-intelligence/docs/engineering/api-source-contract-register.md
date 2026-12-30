# API source contract register

Documentation access date: 29 December 2026.  
DE-04.1A update: 29 December 2026. Proposed metadata sources below are not executable catalog entries.

This is the DE-02 endpoint-level register. Machine-readable contracts are authoritative for identifiers, classification, dependencies, and validation: `config/contracts/source-catalog-1.json`. This document records documented behavior, authentication constraints, and unresolved points. It does not claim live tenant validation.

Related documents: [DE-02 source coverage](DE-02-source-coverage-and-contracts.md), [coverage matrix](source-coverage-matrix.md), [enterprise prerequisites](enterprise-api-prerequisites.md).

## How to read this register

Token audiences are not interchangeable. Power BI REST uses `https://analysis.windows.net/powerbi/api`. Microsoft Graph uses `https://graph.microsoft.com`. Fabric REST uses the Fabric resource documented on each API page.

Power BI admin APIs that support service principal authentication document that the app must not have admin-consent-required Power BI permissions, and that **Service principals can access read-only admin APIs** must be enabled: https://learn.microsoft.com/en-us/fabric/admin/enable-service-principal-admin-apis.

A troubleshooting page states that admin API calls can return 401 unless application permissions and admin consent are configured: https://learn.microsoft.com/en-us/power-bi/developer/embedded/troubleshoot-rest-api. That statement conflicts with the admin API reference pages. Live integration testing is required.

Preview sources are optional. Delegated-only sources are not supported unattended acquisition.

## Current executable Power BI sources

### `powerbi.modified_workspaces`

| Item | Contract |
| --- | --- |
| Endpoint | `GET https://api.powerbi.com/v1.0/myorg/admin/workspaces/modified` |
| Query | Optional `modifiedSince`, `excludePersonalWorkspaces`, `excludeInActiveWorkspaces` |
| Response | JSON array of `{id}` |
| Incremental | `modifiedSince` must be 30 minutes to 30 days before the call. Omitting it returns all workspace ids |
| Limit | 30 requests/hour |
| Auth | Fabric administrator or service principal |
| Disposition | Corrected. Current extractor omits `modifiedSince` |
| Documentation | https://learn.microsoft.com/en-us/rest/api/power-bi/admin/workspace-info-get-modified-workspaces |

Scanner run guide: full scan first, then incremental scans with `modifiedSince` set to the previous scan start. https://learn.microsoft.com/en-us/fabric/governance/metadata-scanning-run

### `powerbi.workspace_scanner`

| Operation | Method | Path | Success |
| --- | --- | --- | --- |
| PostWorkspaceInfo | POST | `/v1.0/myorg/admin/workspaces/getInfo` | 202 |
| GetScanStatus | GET | `/v1.0/myorg/admin/workspaces/scanStatus/{scanId}` | 200 |
| GetScanResult | GET | `/v1.0/myorg/admin/workspaces/scanResult/{scanId}` | 200 |

Body: `{ "workspaces": [uuid, ...] }` with 1 to 100 ids. Query flags: `lineage`, `datasourceDetails`, `datasetSchema`, `datasetExpressions`, `getArtifactUsers`. Schema and expressions require metadata scanning to be fully enabled. Maximum 500 getInfo requests/hour and 16 simultaneous requests. Result remains available 24 hours. The run guide documents a Location header for the next step.

Disposition: corrected. Simulator must bind submit, status, and result to the submitted workspace subset.

DE-04.1B: catalog-driven `IngestionEngine` submits the five documented query flags from `config/scanner-capabilities.json`. Defaults are all enabled and each flag is independently configurable. Legacy `sources.json` remains a frozen historical replay artifact and still sends its earlier partial `scan_query`. Omitted-flag Microsoft defaults remain undocumented. Live tenant validation has not been performed.

### `powerbi.activity_events`

| Item | Contract |
| --- | --- |
| Endpoint | `GET /v1.0/myorg/admin/activityevents` |
| Window | Same UTC day, last 28 days, quoted timestamps, or a continuation token |
| Response | `activityEventEntities`, `continuationUri`, `continuationToken` |
| Limit | 200 requests/hour |
| Disposition | Corrected. Do not emit undocumented `lastResultSet`. Missing evidence is not an empty day |
| Documentation | https://learn.microsoft.com/en-us/rest/api/power-bi/admin/get-activity-events |

### `powerbi.refresh_history`

| Item | Contract |
| --- | --- |
| Endpoint | `GET /v1.0/myorg/groups/{groupId}/datasets/{datasetId}/refreshes` |
| Permission | Caller must have Write permission on the dataset. Service principal profile is documented |
| Retention | Default last 60 entries. `$top` optional |
| Disposition | Reclassified as restricted detail. Not tenant admin inventory |
| Documentation | https://learn.microsoft.com/en-us/rest/api/power-bi/datasets/get-refresh-history-in-group |

### `powerbi.capacities`

Inventory only: id, displayName, admins, sku, state, region. No utilization or cost. Disposition: retained. https://learn.microsoft.com/en-us/rest/api/power-bi/admin/get-capacities-as-admin

### `powerbi.workspace_access`

`GET /v1.0/myorg/admin/groups/{groupId}/users`. Explicit workspace roles. 200 requests/hour. Disposition: corrected for fan-out and discovery. https://learn.microsoft.com/en-us/rest/api/power-bi/admin/groups-get-group-users-as-admin

### `powerbi.gateways`

`GET /v1.0/myorg/gateways` returns gateways for which the user is an admin. VNet gateways are not supported. The reviewed page does not document service principal support. No Admin Get Gateways operation appears on https://learn.microsoft.com/en-us/rest/api/power-bi/admin. Disposition: retained with Decision 6 limitation; reclassified as restricted. https://learn.microsoft.com/en-us/rest/api/power-bi/gateways/get-gateways

## Current executable Fabric sources

### `fabric.admin_workspaces`

`GET https://api.fabric.microsoft.com/v1/admin/workspaces`. Continuation token, 10,000 records, 200 requests/hour, 429 `Retry-After`. Service principal and managed identity documented. Disposition: retained.

### `fabric.items`

`GET /v1/workspaces/{workspaceId}/items`. Viewer workspace role. Service principal documented. Response `value` includes `workspaceId`. 500 calls/min. Disposition: reclassified as restricted GA fallback. Workspace identity must not use `folderId`.

## Current executable Graph sources

### `graph.users`

`GET /v1.0/users`. Application permissions include `User.Read.All`. `$select` required for `userType` and `accountEnabled`. Disposition: corrected. Account enabled is not employment.

### `graph.license_details`

`GET /v1.0/users/{id}/licenseDetails`. Application permissions: **Not supported**. Disposition: remains current executable for the demonstration pipeline; unsupported for unattended enterprise acquisition. https://learn.microsoft.com/en-us/graph/api/user-list-licensedetails?view=graph-rest-1.0

### `graph.subscribed_skus`

`GET /v1.0/subscribedSkus`. Application `LicenseAssignment.Read.All`. Not an invoice. Disposition: retained.

## Proposed API and telemetry sources

| Source | Endpoint or mechanism | Why | Viability |
| --- | --- | --- | --- |
| `powerbi.refreshables` | `GET /v1.0/myorg/admin/capacities/refreshables?$top=` | Tenant refresh inventory and aggregates | Unattended with prerequisites |
| `powerbi.admin_groups` | `GET /v1.0/myorg/admin/groups?$top=` | Workspace inventory with paging | Unattended with prerequisites |
| `powerbi.admin_datasets` | `GET /v1.0/myorg/admin/datasets` | Semantic model inventory | Unattended with prerequisites |
| `powerbi.admin_reports` | `GET /v1.0/myorg/admin/reports` | Report inventory and bindings | Unattended with prerequisites |
| `powerbi.admin_datasources` | `GET /v1.0/myorg/admin/datasets/{datasetId}/datasources` | Datasource and gateway binding | Unattended with prerequisites |
| `powerbi.admin_dataset_users` | `GET /v1.0/myorg/admin/datasets/{datasetId}/users` | Model permissions | Unattended with prerequisites |
| `powerbi.admin_report_users` | `GET /v1.0/myorg/admin/reports/{reportId}/users` | Report permissions | Unattended with prerequisites |
| `powerbi.admin_dataflows` | `GET /v1.0/myorg/admin/dataflows` | Power BI dataflow inventory | Unattended with prerequisites |
| `powerbi.admin_dataset_dataflow_links` | `GET /v1.0/myorg/admin/groups/{groupId}/datasets/upstreamDataflows` | Upstream dataflow links | Unattended with prerequisites |
| `powerbi.admin_unused_artifacts` | `GET /v1.0/myorg/admin/groups/{groupId}/unused` | Preview unused items | Optional Preview |
| `fabric.admin_items` | `GET /v1/admin/items` | Tenant item inventory | Optional Preview |
| `fabric.tenant_settings` | `GET /v1/admin/tenantsettings` | Tenant settings | Unattended API |
| `graph.user_license_assignments` | `GET /v1.0/users?$select=id,assignedLicenses,licenseAssignmentStates` | Unattended license assignment | Unattended API |
| `graph.groups` | `GET /v1.0/groups` | Group inventory | Unattended API |
| `graph.group_members` | `GET /v1.0/groups/{id}/members` | Direct membership | Unattended with prerequisites. v1.0 omits service principals |
| `graph.group_transitive_members` | `GET /v1.0/groups/{id}/transitiveMembers` | Nested membership | Unattended API |
| `graph.service_principals` | `GET /v1.0/servicePrincipals` | Application identities | Unattended API |
| `graph.deleted_users` | `GET /v1.0/directory/deletedItems/microsoft.graph.user` | Recently deleted users | Unattended API |
| `telemetry.capacity_overview_events` | Real-Time hub capacity events | Utilization and state | Supported export / telemetry |
| `export.capacity_metrics_app` | Capacity Metrics app | 14-day compute monitoring | Optional export |

Get Refreshables documents that `$top` is required, service principal authentication is supported, and Power BI retains a seven-day refresh history up to sixty refreshes. The sample request on the reviewed page omits `$top`. That documentation inconsistency is recorded; the URI parameter table is treated as authoritative until live validation.

Fabric Admin List Items is Preview, returns `itemEntities`, and documents 10 requests/minute and 200 requests/hour.

## DE-01 gap dispositions

| Finding | Disposition |
| --- | --- |
| Graph groups and memberships | Add `graph.groups`, `graph.group_members`, `graph.group_transitive_members` |
| Service principal identity | Add `graph.service_principals` |
| licenseDetails delegated-only | Keep demonstration source. Add `graph.user_license_assignments`. Do not simulate application support |
| Tenant refresh inventory | Add `powerbi.refreshables`. Retain permissioned refresh history |
| Workspace refresh history | Retain as restricted detail |
| Tenant Fabric items | Keep GA `fabric.items`. Add optional Preview `fabric.admin_items` |
| Gateway inventory | Retain Get Gateways with limitation. Add supplementary gateway inventory |
| Scanner incremental parameters | Correct contract to use `modifiedSince` after the first full scan |
| Fabric item workspace identity | Prefer payload `workspaceId` or request workspace id |
| Activity pagination | Follow documented continuation fields only |
| `lastResultSet` | Undocumented. Remove in simulator work |
| Tenant-independent discovery | Root sources plus fan-out. No hardcoded fictional ids in enterprise contracts |
| Token audiences | Per family. Not interchangeable |

## Unsupported or unavailable

| Need | Finding |
| --- | --- |
| Unattended licenseDetails | Application permissions not supported |
| Tenant gateway list via documented admin API | Not found |
| Historical gateway availability from Get Gateways | Current snapshot only |
| Capacity utilization from Get Capacities As Admin | Inventory only |
| Invoice-grade cost from Graph or capacity APIs | Not available |
| Multi-year activity from the live Activity Events API | 28-day retention |
| Capacity event backfill | Real-Time hub does not backfill history |

## DE-04.1A proposed metadata sources

These sources began as research proposals. DE-04.1C adds executable catalog source `fabric.report_definition`, disabled by default. DE-04.1D adds executable catalog source `fabric.semantic_model_definition`, disabled by default. The other proposed sources remain unimplemented.

| Proposed source | Interface | Unattended classification | Notes |
| --- | --- | --- | --- |
| `proposed.powerbi.report_pages` | Get Pages In Group | Unresolved | Returns name, displayName, and order only |
| `fabric.report_definition` | Get Report Definition | Supported with resource permissions | Implemented as optional acquisition. Read and write permission required. Disabled by default |
| `fabric.semantic_model_definition` | Get Semantic Model Definition | Supported with resource permissions | Implemented as optional acquisition. TMDL or TMSL. Omitted format defaults to TMDL. Read and write permission required. Disabled by default |
| `proposed.fabric.item_definition` | Get Item Definition | Unresolved by item type | Admin visibility does not imply definition access |
| `proposed.fabric.admin_domains` | List Domains | Supported | Tenant-wide domain inventory |
| `proposed.powerbi.deployment_pipelines` | Get Pipelines | Unresolved | Caller-scoped |
| `proposed.xmla.semantic_model_metadata` | XMLA / DMV / TOM | Supported with capacity or licensing | Separate adapter, not HTTP |
| `proposed.fabric.paginated_report_definition` | Paginated report definition | Unresolved | Dedicated definition page was not retrieved |

Attribute-level coverage is in [deep-metadata-acquisition-matrix.md](deep-metadata-acquisition-matrix.md).
