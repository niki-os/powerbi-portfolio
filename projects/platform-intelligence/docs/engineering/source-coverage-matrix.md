# Source coverage matrix

Documentation access date: 29 December 2026.

This matrix records what each intelligence domain can acquire, from where, and with what limitation. Endpoint fields live in [api-source-contract-register.md](api-source-contract-register.md) and `config/contracts/source-catalog-1.json`. Business importance and acquisition viability are independent.

Related documents: [DE-02 source coverage](DE-02-source-coverage-and-contracts.md), [authority and reconciliation](source-authority-and-reconciliation.md), [supplementary evidence](supplementary-evidence-contracts.md).

## Classification reminder

| Dimension | Values |
| --- | --- |
| Business importance | essential foundation, high-value enhancement, optional extension, out of scope |
| Acquisition viability | supported unattended API, supported unattended with prerequisites, optional Preview API, restricted or partial API, supported export or external system, supplementary evidence required, derived information, unsupported, unresolved |

A source can be essential and still unavailable through unattended APIs.

## 6.1 Tenant administration

| Information | Acquisition | Viability | Notes |
| --- | --- | --- | --- |
| Tenant settings | `fabric.tenant_settings` | Supported unattended API | Service principal documented. Continuation token paging. 25 requests/minute |
| Admin API enablement | Same tenant settings plus Fabric admin portal | Supported unattended with prerequisites | Required before Power BI admin collection |
| Delegated tenant settings | Tenant settings payload includes security-group scoping | Supported unattended API | Group names still need Graph group inventory |
| Governance configuration | Organization policy files | Supplementary | Thresholds are not Microsoft API output |
| Tenant operational metadata | Capacities, workspaces, activity | Mixed | No single tenant-status API is used |

## 6.2 Workspace inventory

| Information | Primary source | Fallback / supplement | Notes |
| --- | --- | --- | --- |
| Identifiers | `powerbi.modified_workspaces`, `fabric.admin_workspaces` | `powerbi.admin_groups` | Modified workspaces returns ids only |
| Names, type, state, capacity, tags | `fabric.admin_workspaces` | Scanner result, admin groups | Fabric admin workspaces is the preferred current-state inventory |
| Personal workspaces | Fabric type `Personal`; modified-workspaces exclude flag | Scanner | Do not drop personal workspaces unless the extraction contract says so |
| Access and administration | `powerbi.workspace_access` | Scanner users | Fan-out by workspace id |
| Creation / deletion | Deleted state on Fabric admin workspaces; snapshot comparison | Activity lifecycle operations | No complete created-date field is assumed |

## 6.3 Content and Fabric item inventory

Power BI admin reports, datasets, dashboards, and dataflows do not provide comprehensive Fabric item coverage.

| Item class | Documented source | Coverage note |
| --- | --- | --- |
| Reports, semantic models | Scanner; admin reports/datasets | Scanner remains the current executable inventory |
| Paginated reports | Scanner / Fabric items | Confirm type names per API |
| Dashboards | Scanner; admin dashboards unused in DE-02 catalog as a dedicated source | Optional later |
| Dataflows | `powerbi.admin_dataflows`; Fabric items | Gen1 admin inventory is not Gen2 coverage |
| Lakehouses, warehouses, notebooks, pipelines, other Fabric types | `fabric.items` per workspace; optional Preview `fabric.admin_items` | Core API requires viewer role. Preview admin items are optional |

## 6.4 Metadata and lineage

| Relationship | Direct observation | Inference / limitation |
| --- | --- | --- |
| Report to semantic model | Scanner `datasetId`; admin reports | Direct |
| Cross-workspace binding | Scanner historical snapshots | Direct when the snapshot records the binding |
| Semantic model data sources | Scanner `datasourceDetails`; `powerbi.admin_datasources` | Direct |
| Gateway binding | Datasource `gatewayId` | Direct when present. Empty means unbound, not missing evidence |
| Upstream dataflows | Scanner `lineage`; `powerbi.admin_dataset_dataflow_links` | Direct for documented Power BI dataflows |
| Tables, columns, measures, expressions | Scanner with metadata scanning fully enabled | Requires tenant settings. Current executable scanner leaves schema and expressions false |
| Endorsement and sensitivity | Scanner / item metadata where returned | Labels APIs remain optional |
| Fabric item relationships | Item inventory plus later relationship APIs | Do not infer from names |

## 6.5 Activity and audit events

`powerbi.activity_events` is the essential activity source.

| Contract point | Documented behavior |
| --- | --- |
| Window | `startDateTime` and `endDateTime` in the same UTC day, last 28 days, or a continuation token |
| Pagination | `continuationUri` / `continuationToken`. `lastResultSet` is not a documented response field |
| Retention | 28 days. Continuous capture is required for longer history |
| Filtering | `$filter` on `Activity` and/or `UserId` |
| Payload | Operation-specific. Microsoft 365 Management Activity schema is referenced |
| Classification | Prompt 28G.2 taxonomy remains in Gold until the approved Silver move. DE-02 does not change inactivity methodology |

Source-contract deficiencies that affect consumption classification:

- Missing item identifiers leave events unattributed.
- Dashboard identifiers are not retained in current Silver activity.
- Delayed availability and duplicate `Id` values must be handled without treating a failed day as empty.
- Operation names must come from documented activity operations, not invented labels.

## 6.6 Security and access

| Evidence | Source | Limitation |
| --- | --- | --- |
| Workspace roles | `powerbi.workspace_access` | Explicit assignment, not effective item access |
| Item permissions | Scanner `getArtifactUsers`; admin dataset/report users | Workspace membership is not proof of item permission |
| Group access | Workspace assignment of a group principal plus Graph membership | Nested membership requires transitive members |
| Service principal access | Workspace/item user APIs with `principalType` App | Graph v1.0 group members omit service principals |
| Guest access | Graph `userType` plus access extracts | Guest is not automatically unauthorized |
| Effective access | Derived | Must remain labeled as inferred |

## 6.7 Identity and directory

| Information | Source | Limitation |
| --- | --- | --- |
| Users | `graph.users` | `accountEnabled` is not employment status |
| Groups and membership | `graph.groups`, `graph.group_members`, `graph.group_transitive_members` | v1.0 members known issue for service principals |
| Service principals | `graph.service_principals` | Needed to resolve App principals |
| Deleted users | `graph.deleted_users` | Recently deleted only. Retention window needs live confirmation |
| Employment | `supplementary.employment_status` | Directory state is insufficient |

## 6.8 Licensing

| Information | Source | Limitation |
| --- | --- | --- |
| Subscribed SKUs | `graph.subscribed_skus` | Inventory, not expenditure |
| User assignment | `graph.user_license_assignments` | Application permissions supported on the user resource |
| Direct versus inherited | `licenseAssignmentStates` | `assignedLicenses` does not distinguish |
| Service-plan provisioning | `graph.license_details` | Application permissions not supported. Unsupported for unattended acquisition |
| Expenditure | `supplementary.license_expenditure` | Commercial evidence |

## 6.9 Refresh and semantic model operations

| Need | Source | Scope |
| --- | --- | --- |
| Tenant refreshable inventory and aggregate statistics | `powerbi.refreshables` | Admin API. `$top` required. Seven-day / 60-refresh window. A refreshable is a dataset refreshed at least once or with a valid schedule |
| Individual execution records | `powerbi.refresh_history` | Requires dataset Write. Default last 60. Not an admin API |
| Schedules | Refreshables `refreshSchedule` | Aggregate source |
| Gateway / datasource dependency | Datasource APIs and scanner | Separate from refresh execution |

Tenant collection cannot assume the service principal has Write permission on every dataset. Aggregate refreshables and permissioned history are different evidence classes.

## 6.10 Gateways

| Need | Finding |
| --- | --- |
| Get Gateways | Returns gateways for which the caller is an admin. Service principal support is not documented on the reviewed page |
| Tenant-wide admin gateway list | Not found on the Power BI Admin index |
| Gateway ids on models | Datasource `gatewayId` |
| Historical availability | Not provided by Get Gateways. Remains supplementary |
| Decision 6 | Endpoint retained with an explicit limitation. Not classified as supported unattended tenant inventory |

## 6.11 Capacity and performance

| Need | Source | Not this source |
| --- | --- | --- |
| Capacity inventory, SKU, state | `powerbi.capacities` | Utilization |
| Workspace assignment | Fabric admin workspaces `capacityId` | Cost |
| Utilization, delay, rejection, throttling | Real-Time hub capacity overview events; Capacity Metrics app | Get Capacities As Admin |
| Demonstration hourly summary | `supplementary.capacity_performance` | Native admin REST output |

## 6.12 Commercial and FinOps

License assignment and capacity SKU are technical inventory. Actual expenditure, agreements, and allocation rules are organization-specific. A capacity SKU does not uniquely determine cost.

## 6.13 Operational reliability

No Microsoft incident-management API is used. Gateway availability history, incidents, and maintenance windows remain supplementary or external. Capacity state events can enrich reliability analysis after a supported export path exists. Organization-specific incident data must not be invented as native API coverage.

## Minimum viable enterprise foundation

Unattended API sources:

- `fabric.admin_workspaces`
- `powerbi.modified_workspaces`
- `powerbi.workspace_scanner`
- `powerbi.activity_events`
- `powerbi.workspace_access`
- `powerbi.capacities`
- `powerbi.refreshables`
- `graph.users`
- `graph.groups`
- `graph.group_members`
- `graph.user_license_assignments`
- `graph.subscribed_skus`

Required non-API evidence for the current analytical foundation:

- Freshness, workload, and governance policy
- Incident and gateway-availability evidence
- Capacity performance export or telemetry
- License and capacity expenditure
- Gateway inventory supplement until an unattended tenant gateway path is proven
- Lifecycle dates that APIs do not provide

Optional and not mandatory: Preview `fabric.admin_items`, Preview unused artifacts, Capacity Metrics app, Real-Time hub events.
