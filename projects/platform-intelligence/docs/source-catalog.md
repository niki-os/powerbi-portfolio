# Source catalog

The registry is `config/sources.json`. Classification `api_shaped_fixture` means the response is shaped from public documentation and served by the simulator. Other classifications are original demonstration contracts.

| Source | Family | Strategy | Pagination | Endpoint or file |
| --- | --- | --- | --- | --- |
| `powerbi.modified_workspaces` | Power BI | snapshot | none | `GET /v1.0/myorg/admin/workspaces/modified` |
| `powerbi.workspace_scanner` | Power BI | async scan | none | `POST /v1.0/myorg/admin/workspaces/getInfo`, then status and result |
| `powerbi.activity_events` | Power BI | incremental daily | continuation URI | `GET /v1.0/myorg/admin/activityevents` |
| `powerbi.refresh_history` | Power BI | snapshot | none | `GET /v1.0/myorg/groups/{groupId}/datasets/{datasetId}/refreshes` |
| `powerbi.capacities` | Power BI | snapshot | none | `GET /v1.0/myorg/admin/capacities` |
| `powerbi.workspace_access` | Power BI | snapshot | none | `GET /v1.0/myorg/admin/groups/{groupId}/users` |
| `powerbi.gateways` | Power BI | snapshot | none | `GET /v1.0/myorg/gateways` |
| `fabric.admin_workspaces` | Fabric | snapshot | continuation token | `GET /v1/admin/workspaces` |
| `fabric.items` | Fabric | snapshot | continuation token | `GET /v1/workspaces/{workspaceId}/items` |
| `graph.users` | Graph | snapshot | `@odata.nextLink` | `GET /v1.0/users` |
| `graph.license_details` | Graph | snapshot | none | `GET /v1.0/users/{id}/licenseDetails` |
| `graph.subscribed_skus` | Graph | snapshot | none | `GET /v1.0/subscribedSkus` |
| `supplementary.ownership_registry` | Supplementary operational | records | file | Ownership authority for a later phase |
| `supplementary.item_permissions` | Supplementary operational | records | file | Item permission grants and empty observations |
| `supplementary.freshness_requirements` | Configuration | records | file | Freshness rules per model |
| `supplementary.gateway_architecture` | Configuration | records | file | `cloud_preferred`, `gateway_required`, or `either` |
| `supplementary.gateway_availability` | Supplementary operational | records | file | Availability intervals |
| `supplementary.incidents` | Supplementary operational | records | file | Incident rows |
| `supplementary.capacity_performance` | Supplementary operational | records | file | Hourly capacity summary |
| `supplementary.license_expenditure` | Supplementary financial | records | file | Demonstration dollars |
| `supplementary.capacity_expenditure` | Supplementary financial | records | file | Demonstration dollars by capacity |
| `supplementary.workload_requirements` | Configuration | records | file | License requirement and capacity placement |
| `supplementary.governance_policy` | Configuration | document | file | Policy version and unused-content window |
| `supplementary.governance_exceptions` | Configuration | records | file | Effective-dated exceptions |
| `supplementary.approved_external_admins` | Configuration | records | file | External admin allow list |
| `supplementary.adoption_targets` | Configuration | document | file | Monthly active-user target |
| `supplementary.content_lifecycle` | Supplementary operational | records | file | Created and deleted timestamps for reports and models |

Reports and semantic models are read from the scanner result. There is no separate Get Reports or Get Datasets source. Workspace access uses the admin group-users operation. Graph groups are not a source. Gateway availability is not inferred from the current gateway list. Capacity utilization is not inferred from the capacity inventory.

Each registry entry records the public URL or, for supplementary sources, states that the contract is original. Limitations that affect later coverage, such as the 60-row refresh history cap and the one-day activity request, are stored on the source entry.

The smoke group contains every source above. Fixtures contain one or two records, not a full enterprise.
