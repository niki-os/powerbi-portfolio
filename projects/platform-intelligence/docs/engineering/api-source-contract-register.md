# API source contract register

Documentation access date: 29 December 2026.

This register records currently configured sources, documented contracts, authentication constraints, simulator coverage, and source gaps. It does not claim live tenant validation. Endpoint behavior is taken from public Microsoft documentation. Where documentation is incomplete or internally inconsistent, the uncertainty is stated.

Related documents: [DE-01 architecture audit](DE-01-architecture-audit.md), [simulator fidelity](api-simulator-fidelity-assessment.md), [enterprise transferability](enterprise-transferability-assessment.md).

## How to read this register

| Field | Meaning |
| --- | --- |
| Current implementation | What `config/sources.json` and the ingestion code actually do |
| Simulator fidelity | Whether the demonstration transport reproduces the documented request/response contract |
| Service principal | Whether the reviewed page documents service principal or application-permission support |

Token audiences are not interchangeable. Power BI REST APIs document resource `https://analysis.windows.net/powerbi/api`. Microsoft Graph uses `https://graph.microsoft.com`. Fabric REST APIs use the Fabric resource documented on each Fabric API page. A single access token must not be assumed valid across families.

Power BI admin APIs that support service principal authentication also document that the Microsoft Entra app must not have admin-consent-required Power BI permissions, and that tenant setting **Service principals can access read-only admin APIs** must be enabled. See [Enable service principal authentication for admin APIs](https://learn.microsoft.com/en-us/fabric/admin/enable-service-principal-admin-apis).

A troubleshooting page states that admin API calls can return 401 unless application permissions and admin consent are configured: [Troubleshoot Power BI REST APIs](https://learn.microsoft.com/en-us/power-bi/developer/embedded/troubleshoot-rest-api). That statement conflicts with the admin API reference pages. Live integration testing is required to resolve the conflict. This audit does not choose one statement as proven.

## Currently configured Power BI REST sources

### `powerbi.modified_workspaces`

| Item | Finding |
| --- | --- |
| Family / method / version | Power BI REST, `GET`, v1.0 |
| Endpoint | `https://api.powerbi.com/v1.0/myorg/admin/workspaces/modified` |
| Query parameters | Optional `modifiedSince`, `excludePersonalWorkspaces`, `excludeInActiveWorkspaces` |
| Response | JSON array of `{id}` |
| Pagination | None documented |
| Incremental | `modifiedSince` must be 30 minutes to 30 days before the call |
| Throttling | Maximum 30 requests per hour |
| Auth | Fabric administrator or service principal. Delegated scope `Tenant.Read.All` or `Tenant.ReadWrite.All` is for delegated tokens only |
| Implementation | `config/sources.json`; `extract.run_scanner` always calls this path with no query parameters |
| Simulator | Smoke fixture is a one-element array. Kinfield returns `modified` from `fixtures/kinfield/api/scanner/{date}.json`. No `modifiedSince` filtering |
| Documentation | https://learn.microsoft.com/en-us/rest/api/power-bi/admin/workspace-info-get-modified-workspaces |

The scanner run guide recommends a full scan without `modifiedSince`, then incremental scans with `modifiedSince` set to the previous scan start: https://learn.microsoft.com/en-us/fabric/governance/metadata-scanning-run.

### `powerbi.workspace_scanner`

The configured source covers three documented operations.

| Operation | Method | Path | Success |
| --- | --- | --- | --- |
| PostWorkspaceInfo | `POST` | `/v1.0/myorg/admin/workspaces/getInfo` | 202 Scan Request |
| GetScanStatus | `GET` | `/v1.0/myorg/admin/workspaces/scanStatus/{scanId}` | 200 Scan Request |
| GetScanResult | `GET` | `/v1.0/myorg/admin/workspaces/scanResult/{scanId}` | 200 Workspace Info Response |

| Item | Finding |
| --- | --- |
| Query on submit | `lineage`, `datasourceDetails`, `datasetSchema`, `datasetExpressions`, `getArtifactUsers` |
| Body | `{ "workspaces": [uuid, ...] }` with 1 to 100 ids |
| Async behavior | Poll status until success or failure. Result remains available for 24 hours. Recommended poll interval 30 to 60 seconds |
| Concurrency | Maximum 16 simultaneous requests. Maximum 500 getInfo/scanResult requests per hour. Status: 10,000 requests per hour |
| Tenant settings | `datasetSchema` or `datasetExpressions` require metadata scanning to be fully enabled |
| Auth | Fabric administrator or service principal, same admin-API constraints as above |
| Implementation | `extract.run_scanner` discovers ids, batches 100, submits, polls, then reads the result. Query flags are in `config/sources.json` (`lineage=false`, `datasourceDetails=true`, `datasetSchema=false`, `datasetExpressions=false`, `getArtifactUsers=true`) |
| Simulator | Submit returns a prebuilt scan id. Status is generated as `NotStarted` then `Succeeded`. Result is the full snapshot for `observation_at`, not the submitted workspace subset. Request body is not validated |
| Documentation | https://learn.microsoft.com/en-us/rest/api/power-bi/admin/workspace-info-post-workspace-info ; https://learn.microsoft.com/en-us/rest/api/power-bi/admin/workspace-info-get-scan-status ; https://learn.microsoft.com/en-us/rest/api/power-bi/admin/workspace-info-get-scan-result ; https://learn.microsoft.com/en-us/fabric/governance/metadata-scanning-run |

Scan status samples document `NotStarted` and `Succeeded`. The run guide says to wait until the scan succeeds or fails. `Running` and `Failed` are used by the simulator for tests and are not claimed as sample enum values. See `PROVENANCE.md`.

The getInfo sample response includes a `Location` header URI for the next step. The current extractor constructs status and result URLs from the scan id and does not consume `Location`.

### `powerbi.activity_events`

| Item | Finding |
| --- | --- |
| Endpoint | `GET https://api.powerbi.com/v1.0/myorg/admin/activityevents` |
| Required window | `startDateTime` and `endDateTime` in the same UTC day, last 28 days, wrapped in single quotes. Or a continuation token |
| Optional | `$filter` on `Activity` and/or `UserId` with `eq` and `and` |
| Response | `activityEventEntities`, `continuationUri`, `continuationToken` |
| Pagination | Continuation token / URI |
| Throttling | Maximum 200 requests per hour |
| Retention | Live API accepts only the last 28 days |
| Auth | Fabric administrator or service principal |
| Implementation | `extract.run_incremental` issues one request per UTC day and follows `continuationUri` |
| Simulator | Serves historical Kinfield days outside a live 28-day window. Pages include undocumented convenience field `lastResultSet` |
| Documentation | https://learn.microsoft.com/en-us/rest/api/power-bi/admin/get-activity-events |

The reviewed response definition lists `activityEventEntities`, `continuationToken`, and `continuationUri`. It does not list `lastResultSet`. The extractor already stops when `continuationUri` is absent, so `lastResultSet` is not required for the documented contract.

Activity event property sets vary by operation. The Microsoft 365 Management Activity schema is referenced by the API page. This audit did not independently re-validate every operation schema.

### `powerbi.refresh_history`

| Item | Finding |
| --- | --- |
| Endpoint | `GET https://api.powerbi.com/v1.0/myorg/groups/{groupId}/datasets/{datasetId}/refreshes` |
| Query | Optional `$top`. Default last 60 entries |
| Pagination | None documented |
| Permissions | Caller must have Write permission on the dataset. The page says the call can be made by a service principal profile |
| Scope | `Dataset.ReadWrite.All` or `Dataset.Read.All` |
| Limitations | OneDrive refresh history is not returned |
| Implementation | Smoke config hardcodes one workspace and one dataset. Kinfield replay fans out import models in `replay.py` |
| Simulator | Kinfield filters `api/refreshes.json` to rows with `startTime` on or before `observation_at` and truncates to 60 |
| Documentation | https://learn.microsoft.com/en-us/rest/api/power-bi/datasets/get-refresh-history-in-group |

This is not an admin API. Tenant-wide refresh inventory for a service principal is a different documented surface: Admin Get Refreshables. See the gap section.

### `powerbi.capacities`

| Item | Finding |
| --- | --- |
| Endpoint | `GET https://api.powerbi.com/v1.0/myorg/admin/capacities` |
| Optional | `$expand` |
| Response | `value` array of capacity inventory: id, displayName, admins, sku, state, region, and related admin fields |
| Pagination | None documented |
| Throttling | Maximum 200 requests per hour |
| Auth | Fabric administrator or service principal |
| Implementation | Snapshot extract. Silver keeps id, name, sku, state, region |
| Simulator | Dated Kinfield capacity inventory files |
| Documentation | https://learn.microsoft.com/en-us/rest/api/power-bi/admin/get-capacities-as-admin |

This API does not return utilization, throttling, or cost.

### `powerbi.workspace_access`

| Item | Finding |
| --- | --- |
| Endpoint | `GET https://api.powerbi.com/v1.0/myorg/admin/groups/{groupId}/users` |
| Response | `value` array of group users, including `groupUserAccessRight`, `identifier`, `graphId`, `principalType` |
| Pagination | None documented |
| Throttling | Maximum 200 requests per hour |
| Auth | Fabric administrator or service principal |
| Implementation | Smoke config hardcodes one workspace. Kinfield replay iterates scanner workspace ids |
| Simulator | Dated `api/access/{date}.json` keyed by workspace id |
| Documentation | https://learn.microsoft.com/en-us/rest/api/power-bi/admin/groups-get-group-users-as-admin |

### `powerbi.gateways`

| Item | Finding |
| --- | --- |
| Endpoint | `GET https://api.powerbi.com/v1.0/myorg/gateways` |
| Response | `value` array. Sample includes `id`, `name`, `type`, `publicKey`. `gatewayStatus` is a documented property omitted from the sample |
| Permissions | The user must have gateway admin permissions |
| Scope | `Dataset.ReadWrite.All` or `Dataset.Read.All` |
| Service principal | The reviewed page does not document service principal or admin-API support |
| Limitations | VNet gateways are not supported. This is the caller's current gateway list, not tenant history |
| Implementation | Snapshot extract of `/v1.0/myorg/gateways` |
| Simulator | Dated gateway inventory files, including `gatewayStatus` |
| Documentation | https://learn.microsoft.com/en-us/rest/api/power-bi/gateways/get-gateways |

No Admin Get Gateways operation appears on the Power BI Admin REST index reviewed on 29 December 2026: https://learn.microsoft.com/en-us/rest/api/power-bi/admin. Gateway inventory for an unattended service principal is therefore an open authentication and coverage question.

## Currently configured Fabric REST sources

### `fabric.admin_workspaces`

| Item | Finding |
| --- | --- |
| Endpoint | `GET https://api.fabric.microsoft.com/v1/admin/workspaces` |
| Pagination | `continuationToken`. Maximum 10,000 records per request |
| Filters | `type`, `capacityId`, `name`, `state`, `continuationToken`, `encryptionStatus`, `include` |
| Throttling | Maximum 200 requests per hour. HTTP 429 documents `Retry-After` |
| Auth | Fabric administrator or service principal. Service principal and managed identities documented as supported |
| Implementation | Continuation-token pagination. Silver keeps id, name, type, state, capacityId, tags |
| Simulator | Two-page smoke fixture. Kinfield dated files |
| Documentation | https://learn.microsoft.com/en-us/rest/api/fabric/admin/workspaces/list-workspaces |

### `fabric.items`

| Item | Finding |
| --- | --- |
| Configured endpoint | `GET https://api.fabric.microsoft.com/v1/workspaces/{workspaceId}/items` |
| Permissions | Caller must have a viewer workspace role |
| Auth | User, service principal, and managed identities documented as supported |
| Pagination | `continuationToken` |
| Response | `value` array of items |
| Implementation | Smoke config hardcodes one workspace. Kinfield replay iterates workspaces |
| Simulator | Per-workspace page files. Items include `folderId` |
| Documentation | https://learn.microsoft.com/en-us/rest/api/fabric/core/items/list-items |

This Core API is workspace-scoped. A tenant-wide admin alternative exists: `GET https://api.fabric.microsoft.com/v1/admin/items`. That admin API is Preview, paginates with `continuationToken`, returns `itemEntities` rather than `value`, and documents 10 requests per minute and 200 requests per hour. Documentation: https://learn.microsoft.com/en-us/rest/api/fabric/admin/items/list-items.

Silver currently recovers Fabric item workspace identity with `GROUP_RE = /groups/{uuid}` in `silver/build.py`. Fabric item URLs use `/workspaces/{uuid}/items`, so the code falls back to `folderId`. That is an implementation defect, independent of which Fabric items API is chosen later.

## Currently configured Microsoft Graph sources

### `graph.users`

| Item | Finding |
| --- | --- |
| Endpoint | `GET https://graph.microsoft.com/v1.0/users` |
| Query | `$select=id,displayName,userPrincipalName,userType,accountEnabled` |
| Pagination | `@odata.nextLink`. Default page size 100, maximum 999 |
| Auth | Application permissions include `User.Read.All`, `User.ReadWrite.All`, `Directory.Read.All`, `Directory.ReadWrite.All` |
| Implementation | OData next-link pagination |
| Simulator | Smoke two-page fixture. Kinfield dated user pages |
| Documentation | https://learn.microsoft.com/en-us/graph/api/user-list?view=graph-rest-1.0 |

`userType` and `accountEnabled` require `$select`. The current query does not request `assignedLicenses`.

### `graph.license_details`

| Item | Finding |
| --- | --- |
| Endpoint | `GET https://graph.microsoft.com/v1.0/users/{id}/licenseDetails` |
| Application permissions | Documented as **Not supported** |
| Delegated | Least privileged `LicenseAssignment.Read.All`, plus a supported directory role |
| Implementation | Smoke config hardcodes one user. Kinfield replay iterates every person in `api/licenses.json` |
| Simulator | Per-user `{value: [...]}` payloads. Empty `value` means unlicensed in this demonstration |
| Documentation | https://learn.microsoft.com/en-us/graph/api/user-list-licensedetails?view=graph-rest-1.0 |

This source cannot be transferred to unattended service principal ingestion as currently configured. A documented alternative for application permissions is `GET /users?$select=id,assignedLicenses` on the user resource: https://learn.microsoft.com/en-us/graph/api/resources/user?view=graph-rest-1.0. `assignedLicenses` includes inherited group-based licenses and does not distinguish direct versus inherited assignment. `licenseAssignmentStates` is the documented property for that distinction. Whether `assignedLicenses` is sufficient for the approved licensing KPIs is a later design decision.

Kinfield stores licenses in a single undated `api/licenses.json`. Historical license change is not represented as dated Graph extracts.

### `graph.subscribed_skus`

| Item | Finding |
| --- | --- |
| Endpoint | `GET https://graph.microsoft.com/v1.0/subscribedSkus` |
| Application permissions | `LicenseAssignment.Read.All` or higher documented alternatives |
| Pagination | None required for the reviewed list operation. `$filter` is not supported |
| Implementation | Snapshot extract |
| Simulator | Dated SKU inventory files |
| Documentation | https://learn.microsoft.com/en-us/graph/api/subscribedsku-list?view=graph-rest-1.0 |

This is tenant subscription inventory, not an invoice.

## Currently configured supplementary sources

These sources are original demonstration contracts. They are not Microsoft API responses. Classification is stored on each `config/sources.json` entry. Intake is `supplementary.py`.

| Source | Classification | Information class | Acquisition strategy |
| --- | --- | --- | --- |
| `supplementary.ownership_registry` | supplementary operational | Currently fictional. Ownership may be derived from scanner `configuredBy` / item users, or maintained operationally | Prefer documented scanner or admin user APIs where they exist. Keep a supplementary registry only for authority the APIs do not provide |
| `supplementary.item_permissions` | supplementary operational | Partially available through scanner `getArtifactUsers` and admin item-user APIs | Prefer documented APIs. Keep supplementary only for grants those APIs omit |
| `supplementary.freshness_requirements` | configuration | Organization-specific policy | Configuration, not API output |
| `supplementary.gateway_architecture` | configuration | Organization-specific policy | Configuration |
| `supplementary.gateway_availability` | supplementary operational | Not provided by Get Gateways | Supported export, monitoring system, or manually maintained evidence |
| `supplementary.incidents` | supplementary operational | External operational system | Incident-management export |
| `supplementary.capacity_performance` | supplementary operational | Not provided by Get Capacities As Admin | Capacity Metrics app, Real-Time Hub capacity events, or another supported export. Do not label as native admin API output |
| `supplementary.license_expenditure` | supplementary financial | Finance system | Invoice or cost export |
| `supplementary.capacity_expenditure` | supplementary financial | Finance / Azure cost | Cost export |
| `supplementary.workload_requirements` | configuration | Organization-specific policy | Configuration |
| `supplementary.governance_policy` | configuration | Organization-specific policy | Configuration |
| `supplementary.governance_exceptions` | configuration | Organization-specific policy | Configuration |
| `supplementary.approved_external_admins` | configuration | Organization-specific policy | Configuration |
| `supplementary.adoption_targets` | configuration | Organization-specific policy | Configuration |
| `supplementary.content_lifecycle` | supplementary operational | Partially derivable from repeated snapshots and activity. Scanner samples include report `createdDateTime`. Semantic model created date is not treated as reliable in current docs | Prefer API and snapshot derivation. Keep supplementary only for dates the APIs do not provide |

## Source coverage against platform intelligence needs

| Need | Current coverage | Classification of gap |
| --- | --- | --- |
| Tenant inventory | Scanner, Fabric admin workspaces, capacities, Graph users | Foundation present, with auth and fan-out gaps |
| Workspace discovery | Modified workspaces, Fabric admin workspaces | Foundation present. Admin GetGroupsAsAdmin is unused |
| Content discovery | Scanner reports and datasets. Fabric items per workspace | High-value: admin reports, datasets, Fabric admin items |
| Content lifecycle | Supplementary lifecycle plus snapshots | High-value: derive more from APIs and snapshots |
| Report-to-model relationships | Scanner `datasetId` | Foundation present |
| Fabric item relationships | Workspace items list | Essential: tenant-wide item inventory that a service principal can run without joining every workspace |
| Content consumption | Activity events | Foundation present. 28-day retention requires continuous capture |
| Creation and maintenance | Activity operations plus supplementary lifecycle | Foundation partial |
| Ownership | Supplementary registry | High-value: map documented owner fields before adding more fictional authority |
| Workspace access | Admin group users | Foundation present. Fan-out is replay-only |
| Item-level permissions | Scanner users plus supplementary permissions | Foundation partial |
| Identity and group membership | Graph users only | Essential: Graph groups and memberships |
| Semantic model refresh | Per-dataset refresh history | Essential replacement or supplement: Admin Get Refreshables plus per-dataset history where permissions allow |
| Data source dependencies | Scanner `datasourceDetails=true` | High-value: Admin Get Datasources As Admin |
| Gateway dependencies | Get Gateways plus scanner `gatewayId` | Essential auth review. Datasource APIs provide gateway binding |
| Capacity assignment | Workspace `capacityId` and capacity inventory | Foundation present |
| Capacity utilization | Supplementary hourly summary | High-value: Capacity Metrics app or Real-Time Hub events. No dedicated public metrics REST API was found |
| Platform reliability | Supplementary incidents and gateway intervals | Remain supplementary unless a documented API is identified |
| Governance and compliance | Access, tags, policy files | High-value: unused artifacts, widely shared artifacts, labels if required |
| Licensing | Graph users, license details, subscribed SKUs | Essential: replace licenseDetails for service principal use |
| Cost allocation | Demonstration dollars | Remain supplementary financial evidence |
| Content reuse | Report-to-model bindings | Foundation present |
| Optimization opportunities | Derived in scoring | Analytical, not a source |

## Proposed additional documented sources

Do not add sources merely to increase count. The following are justified by the gaps above.

| Proposed source | Endpoint | Why | Class |
| --- | --- | --- | --- |
| Admin GetGroupsAsAdmin | `GET /v1.0/myorg/admin/groups` | Tenant workspace inventory with `$top`/`$skip` | High-value enhancement |
| Admin GetDatasetsAsAdmin | `GET /v1.0/myorg/admin/datasets` | Tenant semantic model inventory | High-value enhancement |
| Admin GetReportsAsAdmin | `GET /v1.0/myorg/admin/reports` | Tenant report inventory | High-value enhancement |
| Admin GetDatasourcesAsAdmin | `GET /v1.0/myorg/admin/datasets/{datasetId}/datasources` | Data source and gateway binding | High-value enhancement |
| Admin Get Refreshables | `GET /v1.0/myorg/admin/capacities/refreshables` | Tenant refresh summary with documented service principal support. Seven-day / 60-refresh retention | Essential foundation |
| Admin GetDatasetUsersAsAdmin / GetReportUsersAsAdmin | Admin user APIs | Item-level permissions | High-value enhancement |
| Fabric Admin List Items | `GET /v1/admin/items` | Tenant item inventory. Preview | High-value enhancement, with preview caveat |
| Graph groups | `GET /v1.0/groups` | Group inventory | Essential foundation |
| Graph group members | `GET /v1.0/groups/{id}/members` | Membership. v1.0 has a documented issue omitting service principals | Essential foundation |
| Graph user `assignedLicenses` | `GET /v1.0/users?$select=assignedLicenses` | Service-principal-compatible license assignment | Essential foundation |
| Capacity overview events | Real-Time Hub `Microsoft.Fabric.Capacity.Summary` / `.State` | Utilization and throttling. Not a REST inventory API. No historical backfill | High-value enhancement |
| Capacity Metrics app | Documented monitoring app, 14-day compute view | Utilization export path. Not a native admin REST inventory | High-value enhancement |

Get Refreshables documentation: https://learn.microsoft.com/en-us/rest/api/power-bi/admin/get-refreshables.  
GetGroupsAsAdmin: https://learn.microsoft.com/en-us/rest/api/power-bi/admin/groups-get-groups-as-admin.  
GetDatasetsAsAdmin: https://learn.microsoft.com/en-us/rest/api/power-bi/admin/datasets-get-datasets-as-admin.  
GetDatasourcesAsAdmin: https://learn.microsoft.com/en-us/rest/api/power-bi/admin/datasets-get-datasources-as-admin.  
GetReportsAsAdmin: https://learn.microsoft.com/en-us/rest/api/power-bi/admin/reports-get-reports-as-admin.  
Capacity overview events: https://learn.microsoft.com/en-us/fabric/real-time-hub/explore-fabric-capacity-overview-events.  
Capacity Metrics app: https://learn.microsoft.com/en-us/fabric/enterprise/metrics-app.  
Graph groups: https://learn.microsoft.com/en-us/graph/api/group-list?view=graph-rest-1.0.  
Graph group members: https://learn.microsoft.com/en-us/graph/api/group-list-members?view=graph-rest-1.0.

## Unsupported or unavailable through the reviewed interfaces

| Need | Finding |
| --- | --- |
| Historical gateway availability | Get Gateways returns current caller-visible gateways |
| Capacity utilization from Get Capacities As Admin | Inventory only |
| Invoice-grade license or capacity cost | Graph SKU inventory is not billing |
| Multi-year activity history from the live Activity Events API | 28-day retention |
| Refresh history older than the documented refresh retention | Per-dataset API returns the latest 60 by default. Get Refreshables documents seven-day / 60-refresh retention |
| Unattended Graph licenseDetails | Application permissions not supported |
| Tenant gateway list via a documented admin API | Not found on the reviewed Admin index |

## Current simulator coverage summary

The simulator returns API-shaped JSON for the configured paths. It does not implement HTTP, authentication, request validation, documented error bodies, per-endpoint throttling, or tenant-state projection. Kinfield replay does exercise scanner submit/poll/result, activity continuation, and parameterized fan-out. Details are in [api-simulator-fidelity-assessment.md](api-simulator-fidelity-assessment.md).
