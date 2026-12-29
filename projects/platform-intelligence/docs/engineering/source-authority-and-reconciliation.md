# Source authority and reconciliation

Documentation access date: 29 December 2026.

Multiple endpoints expose overlapping facts. One endpoint is not authoritative for every attribute of an entity. Conflicting evidence is preserved. Silent overwrite is not allowed.

Machine-readable source identifiers are in `config/contracts/source-catalog-1.json`.

## Workspace inventory

| Attribute | Primary | Supplementary | Fallback | Reconciliation |
| --- | --- | --- | --- | --- |
| Workspace id | `fabric.admin_workspaces` | `powerbi.modified_workspaces` | `powerbi.admin_groups` | Ids must match. A modified-workspaces id missing from Fabric inventory is incomplete discovery, not a deleted workspace by itself |
| Name, type, state, capacity, tags | `fabric.admin_workspaces` | Scanner workspace object | Admin groups | Prefer Fabric admin current-state. Preserve scanner historical names on snapshot facts |
| Personal workspace flag | Fabric `type=Personal` | Modified-workspaces exclude flag | Scanner | Do not treat exclusion during extraction as proof the workspace never existed |

Historical limitation: admin inventory is current state. Historical names and capacity assignment come from retained snapshots.

## Fabric and Power BI item inventory

| Attribute | Primary | Supplementary | Fallback | Reconciliation |
| --- | --- | --- | --- | --- |
| Tenant Fabric items | Optional Preview `fabric.admin_items` if enabled | Scanner for Power BI artifacts | `fabric.items` per workspace | Preview is not mandatory. Core items require viewer role. Do not use `folderId` as workspace id |
| Reports | Scanner | `powerbi.admin_reports` | Fabric items type Report | Admin reports enrich bindings and created dates. Scanner remains historical snapshot authority for current KPIs until a later mapping is approved |
| Semantic models | Scanner | `powerbi.admin_datasets` | Fabric items type SemanticModel | Same rule |
| Dataflows | `powerbi.admin_dataflows` for Power BI dataflows | Fabric items | Scanner | Gen1 and Gen2 must not be collapsed without type evidence |
| Item workspace identity | Payload `workspaceId` or request workspace id | Admin items `workspaceId` | None | `folderId` is a folder, not a workspace |

## Bindings and lineage

| Attribute | Primary | Enrichment | Conflict handling |
| --- | --- | --- | --- |
| Report-to-model binding | Scanner `datasetId` on the historical snapshot | Admin reports `datasetId` | Keep both observations with source and timestamp. KPI calculations continue to use the approved historical snapshot binding |
| Datasource and gateway id | Scanner datasource details | `powerbi.admin_datasources` | Empty `gatewayId` means unbound. Missing datasource extract is unavailable |
| Upstream dataflows | `powerbi.admin_dataset_dataflow_links` | Scanner lineage | Direct links only. Do not infer from similar names |

## Access and identity

| Attribute | Primary | Enrichment | Limitation |
| --- | --- | --- | --- |
| Workspace roles | `powerbi.workspace_access` | Scanner users | Explicit assignment |
| Item permissions | Scanner `getArtifactUsers` | Admin dataset/report users; residual `supplementary.item_permissions` | Workspace membership is not item permission |
| User attributes | `graph.users` | Deleted users | `accountEnabled` is not employment |
| Group membership | `graph.group_members` and transitive members | Workspace group principals | v1.0 members omit service principals |
| Service principal identity | `graph.service_principals` | Access `principalType=App` | Needed to resolve App identifiers |

Effective access is derived and must be labeled inferred.

## Licensing and capacity

| Attribute | Primary | Fallback | Not authoritative for |
| --- | --- | --- | --- |
| User license assignment | `graph.user_license_assignments` | Current executable `graph.license_details` in the demonstration pipeline only | Expenditure |
| Direct versus inherited license | `licenseAssignmentStates` | None | Service-plan provisioning detail from licenseDetails |
| Tenant SKUs | `graph.subscribed_skus` | None | Invoice cost |
| Capacity inventory | `powerbi.capacities` | Refreshables expand | Utilization or cost |
| Capacity assignment | Fabric workspace `capacityId` | Scanner | Expenditure |

## Refresh

| Attribute | Primary | Detail source | Limitation |
| --- | --- | --- | --- |
| Refreshable inventory and aggregates | `powerbi.refreshables` | None | Seven-day / 60-refresh window. Datasets never refreshed and without a schedule are absent |
| Individual executions | `powerbi.refresh_history` where Write permission exists | Refreshables `lastRefresh` | Aggregate last refresh is not a complete execution history |

## Gateways

| Attribute | Primary | Fallback | Limitation |
| --- | --- | --- | --- |
| Caller-visible gateway inventory | `powerbi.gateways` | `supplementary.gateway_inventory` | Not tenant-wide. Service principal support unresolved |
| Model gateway dependency | Datasource `gatewayId` | Scanner | Binding evidence, not gateway health |
| Availability history | `supplementary.gateway_availability` | None | Get Gateways is a current snapshot |

## Conflict handling requirements

1. Store source id, extraction timestamp, and observation timestamp with each fact.
2. If two sources disagree on a current-state attribute, keep both and mark the conflict.
3. Historical KPI calculations continue to use the approved evidence contracts until an analytical change is explicitly approved.
4. Enrichment sources add attributes. They do not create a second operational entity for the same id.
5. Missing evidence remains missing. It is not reconciled to an empty successful extract.
