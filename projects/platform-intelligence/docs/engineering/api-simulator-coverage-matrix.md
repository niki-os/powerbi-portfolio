# API simulator coverage matrix

Catalog version: `source-catalog-1`. All 49 source contracts are listed. Not every contract is a REST endpoint.

| Source | Family | Acquisition viability | DE-03 status | Simulator | Extractor |
| --- | --- | --- | --- | --- | --- |
| powerbi.modified_workspaces | powerbi | supported_unattended_with_prerequisites | Implemented endpoint simulator | Implemented | Existing extractor retained |
| powerbi.workspace_scanner | powerbi | supported_unattended_with_prerequisites | Implemented endpoint simulator | Implemented | Existing extractor retained |
| powerbi.activity_events | powerbi | supported_unattended_with_prerequisites | Implemented endpoint simulator | Implemented | Existing extractor retained |
| powerbi.refresh_history | powerbi | restricted_or_partial_api | Restricted or caller-scoped capability | Implemented | Existing extractor retained |
| powerbi.refreshables | powerbi | supported_unattended_with_prerequisites | Implemented endpoint simulator | Implemented | Supported but not yet implemented extractor |
| powerbi.capacities | powerbi | supported_unattended_with_prerequisites | Implemented endpoint simulator | Implemented | Existing extractor retained |
| powerbi.workspace_access | powerbi | supported_unattended_with_prerequisites | Implemented endpoint simulator | Implemented | Existing extractor retained |
| powerbi.gateways | powerbi | restricted_or_partial_api | Restricted or caller-scoped capability | Implemented | Existing extractor retained |
| powerbi.admin_groups | powerbi | supported_unattended_with_prerequisites | Implemented endpoint simulator | Implemented | Supported but not yet implemented extractor |
| powerbi.admin_datasets | powerbi | supported_unattended_with_prerequisites | Implemented endpoint simulator | Implemented | Supported but not yet implemented extractor |
| powerbi.admin_reports | powerbi | supported_unattended_with_prerequisites | Implemented endpoint simulator | Implemented | Supported but not yet implemented extractor |
| powerbi.admin_datasources | powerbi | supported_unattended_with_prerequisites | Deferred implementation | Unimplemented; requests fail explicitly | Deferred |
| powerbi.admin_dataset_users | powerbi | supported_unattended_with_prerequisites | Deferred implementation | Unimplemented; requests fail explicitly | Deferred |
| powerbi.admin_report_users | powerbi | supported_unattended_with_prerequisites | Deferred implementation | Unimplemented; requests fail explicitly | Deferred |
| fabric.admin_workspaces | fabric | supported_unattended_api | Implemented endpoint simulator | Implemented | Existing extractor retained |
| fabric.items | fabric | restricted_or_partial_api | Restricted or caller-scoped capability | Implemented | Existing extractor retained |
| fabric.admin_items | fabric | optional_preview_api | Optional Preview capability | Implemented | Supported but not yet implemented extractor |
| fabric.tenant_settings | fabric | supported_unattended_api | Implemented endpoint simulator | Implemented | Supported but not yet implemented extractor |
| graph.users | graph | supported_unattended_api | Implemented endpoint simulator | Implemented | Existing extractor retained |
| graph.user_license_assignments | graph | supported_unattended_api | Implemented endpoint simulator | Implemented | Supported but not yet implemented extractor |
| graph.license_details | graph | unsupported | Unsupported unattended acquisition | Implemented | Existing extractor retained |
| graph.subscribed_skus | graph | supported_unattended_api | Implemented endpoint simulator | Implemented | Existing extractor retained |
| graph.groups | graph | supported_unattended_api | Implemented endpoint simulator | Implemented | Supported but not yet implemented extractor |
| graph.group_members | graph | supported_unattended_with_prerequisites | Implemented endpoint simulator | Implemented | Supported but not yet implemented extractor |
| graph.group_transitive_members | graph | supported_unattended_api | Implemented endpoint simulator | Implemented | Supported but not yet implemented extractor |
| graph.service_principals | graph | supported_unattended_api | Implemented endpoint simulator | Implemented | Supported but not yet implemented extractor |
| graph.deleted_users | graph | supported_unattended_api | Implemented endpoint simulator | Implemented | Supported but not yet implemented extractor |
| powerbi.admin_dataflows | powerbi | supported_unattended_with_prerequisites | Implemented endpoint simulator | Implemented | Supported but not yet implemented extractor |
| powerbi.admin_dataset_dataflow_links | powerbi | supported_unattended_with_prerequisites | Deferred implementation | Unimplemented; requests fail explicitly | Deferred |
| powerbi.admin_unused_artifacts | powerbi | optional_preview_api | Optional Preview capability | Implemented | Supported but not yet implemented extractor |
| telemetry.capacity_overview_events | telemetry | supported_export_or_external_system | External telemetry acquisition | Not simulated as a native Microsoft REST endpoint | Deferred |
| export.capacity_metrics_app | telemetry | supported_export_or_external_system | External telemetry acquisition | Not simulated as a native Microsoft REST endpoint | Deferred |
| supplementary.ownership_registry | supplementary | supplementary_evidence_required | Supplementary acquisition | Not an API simulator source | Existing supplementary intake |
| supplementary.item_permissions | supplementary | supplementary_evidence_required | Supplementary acquisition | Not an API simulator source | Existing supplementary intake |
| supplementary.freshness_requirements | supplementary | supplementary_evidence_required | Supplementary acquisition | Not an API simulator source | Existing supplementary intake |
| supplementary.gateway_architecture | supplementary | derived_information | Supplementary acquisition | Not an API simulator source | Existing supplementary intake |
| supplementary.gateway_availability | supplementary | supplementary_evidence_required | Supplementary acquisition | Not an API simulator source | Existing supplementary intake |
| supplementary.incidents | supplementary | supported_export_or_external_system | Supplementary acquisition | Not an API simulator source | Existing supplementary intake |
| supplementary.capacity_performance | supplementary | supported_export_or_external_system | Supplementary acquisition | Not an API simulator source | Existing supplementary intake |
| supplementary.license_expenditure | supplementary | supplementary_evidence_required | Supplementary acquisition | Not an API simulator source | Existing supplementary intake |
| supplementary.capacity_expenditure | supplementary | supplementary_evidence_required | Supplementary acquisition | Not an API simulator source | Existing supplementary intake |
| supplementary.workload_requirements | supplementary | supplementary_evidence_required | Supplementary acquisition | Not an API simulator source | Existing supplementary intake |
| supplementary.governance_policy | supplementary | supplementary_evidence_required | Supplementary acquisition | Not an API simulator source | Existing supplementary intake |
| supplementary.governance_exceptions | supplementary | supplementary_evidence_required | Supplementary acquisition | Not an API simulator source | Existing supplementary intake |
| supplementary.approved_external_admins | supplementary | supplementary_evidence_required | Supplementary acquisition | Not an API simulator source | Existing supplementary intake |
| supplementary.adoption_targets | supplementary | supplementary_evidence_required | Supplementary acquisition | Not an API simulator source | Existing supplementary intake |
| supplementary.content_lifecycle | supplementary | derived_information | Supplementary acquisition | Not an API simulator source | Existing supplementary intake |
| supplementary.employment_status | supplementary | supplementary_evidence_required | Supplementary acquisition | Not an API simulator source | Deferred |
| supplementary.gateway_inventory | supplementary | supplementary_evidence_required | Supplementary acquisition | Not an API simulator source | Deferred |

Shared transport support exists for GET and POST through the API client, simulated transport, and HTTP transport.
Preview sources remain disabled by default.
Unimplemented API routes return `NoImplementedRoute` rather than a generic success payload.
