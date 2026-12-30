# DE-04 acquisition coverage matrix

Statuses describe catalog-driven acquisition after DE-04. Simulator availability alone is not treated as executable acquisition.

| Source | Status | Notes |
| --- | --- | --- |
| `powerbi.modified_workspaces` | Fully executable acquisition | Root discovery. Incremental `modifiedSince` supported. |
| `powerbi.workspace_scanner` | Fully executable acquisition | Batched async scan. Resume polls a persisted scan identifier. |
| `powerbi.activity_events` | Fully executable acquisition | UTC day windows, overlap, 28-day retention. |
| `powerbi.refresh_history` | Executable with resource restrictions | Requires workspace write access. Unauthorized is not empty history. |
| `powerbi.refreshables` | Fully executable acquisition | Snapshot. Not complete refresh execution history. |
| `powerbi.capacities` | Fully executable acquisition | Tenant capacity inventory. |
| `powerbi.workspace_access` | Fully executable acquisition | Fan-out from discovered workspaces. |
| `powerbi.gateways` | Unsupported unattended acquisition | Caller-scoped. Not tenant-wide gateway inventory. |
| `powerbi.admin_groups` | Simulator available but extractor deferred | Not required for the Core foundation. |
| `powerbi.admin_datasets` | Fully executable acquisition | Used for dataset discovery. |
| `powerbi.admin_reports` | Fully executable acquisition | Used for report discovery. |
| `powerbi.admin_datasources` | Deferred implementation | Simulator endpoint is not implemented. |
| `powerbi.admin_dataset_users` | Deferred implementation | Simulator endpoint is not implemented. |
| `powerbi.admin_report_users` | Deferred implementation | Simulator endpoint is not implemented. |
| `fabric.admin_workspaces` | Fully executable acquisition | Root Fabric workspace inventory. |
| `fabric.items` | Executable with resource restrictions | Requires workspace membership. Not complete Fabric tenant inventory. |
| `fabric.admin_items` | Optional executable acquisition | Extended profile only. Disabled by default. |
| `fabric.tenant_settings` | Fully executable acquisition | Snapshot. |
| `graph.users` | Fully executable acquisition | Paginated directory snapshot. |
| `graph.user_license_assignments` | Fully executable acquisition | `assignedLicenses` and `licenseAssignmentStates`. KPI contract unchanged. |
| `graph.license_details` | Unsupported unattended acquisition | Delegated-only. Not used for unattended acquisition. |
| `graph.subscribed_skus` | Fully executable acquisition | SKU inventory. |
| `graph.groups` | Fully executable acquisition | Root group discovery. |
| `graph.group_members` | Fully executable acquisition | Direct members. Graph v1.0 omits service principals. |
| `graph.group_transitive_members` | Fully executable acquisition | Transitive user expansion where supported. |
| `graph.service_principals` | Fully executable acquisition | Application inventory. |
| `graph.deleted_users` | Simulator available but extractor deferred | Not required for the Core foundation. |
| `powerbi.admin_dataflows` | Simulator available but extractor deferred | Proposed enhancement. |
| `powerbi.admin_dataset_dataflow_links` | Deferred implementation | Simulator endpoint is not implemented. |
| `powerbi.admin_unused_artifacts` | Optional executable acquisition | Extended profile only. Does not replace inactivity methodology. |
| `telemetry.capacity_overview_events` | External telemetry or export intake | Not a REST inventory API. |
| `export.capacity_metrics_app` | External telemetry or export intake | Requires an enterprise export mechanism. |
| `supplementary.ownership_registry` | Supplementary acquisition | File intake. Not a Microsoft API response. |
| `supplementary.item_permissions` | Supplementary acquisition | File intake. |
| `supplementary.freshness_requirements` | Supplementary acquisition | File intake. |
| `supplementary.gateway_architecture` | Supplementary acquisition | File intake. |
| `supplementary.gateway_availability` | Supplementary acquisition | File intake. |
| `supplementary.incidents` | Supplementary acquisition | File intake. |
| `supplementary.capacity_performance` | Supplementary acquisition | File intake. |
| `supplementary.license_expenditure` | Supplementary acquisition | File intake. |
| `supplementary.capacity_expenditure` | Supplementary acquisition | File intake. |
| `supplementary.workload_requirements` | Supplementary acquisition | File intake. |
| `supplementary.governance_policy` | Supplementary acquisition | File intake. |
| `supplementary.governance_exceptions` | Supplementary acquisition | File intake. |
| `supplementary.approved_external_admins` | Supplementary acquisition | File intake. |
| `supplementary.adoption_targets` | Supplementary acquisition | File intake. |
| `supplementary.content_lifecycle` | Supplementary acquisition | File intake. |
| `supplementary.employment_status` | Deferred implementation | Proposed supplementary contract. No demonstration file in the current executable set. |
| `supplementary.gateway_inventory` | Deferred implementation | Required later because Get Gateways is caller-scoped. |

No supported essential Core source was silently deferred.

## DE-04.1A deep metadata note

DE-04.1B requests the five documented Scanner detail flags by default and preserves returned nested metadata in Bronze. DE-04.1C adds optional report definition acquisition, disabled by default. DE-04.1D adds optional semantic model definition acquisition, disabled by default. DE-04.1E integrates those capabilities and closes the deep metadata acquisition workstream. Domains, pipelines, and XMLA remain unimplemented. Live tenant validation remains outstanding. See [deep-metadata-acquisition-matrix.md](deep-metadata-acquisition-matrix.md).

| Proposed source | Status | Notes |
| --- | --- | --- |
| Detailed scanner flags | Implemented enhancement of `powerbi.workspace_scanner` | Requested by default and independently configurable. Not live-validated |
| `fabric.report_definition` | Optional, disabled by default | Write permission required. Live validation outstanding |
| `fabric.semantic_model_definition` | Optional, disabled by default | Write permission required. Live validation outstanding |
| `proposed.powerbi.report_pages` | Proposed | Service principal support unresolved |
| `proposed.fabric.admin_domains` | Proposed | Not cataloged |
| `proposed.xmla.semantic_model_metadata` | Proposed optional adapter | Not an HTTP source |
