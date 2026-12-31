# Silver to Gold compatibility plan

Status: approved architecture. DE-06B through DE-06E kept Gold on legacy Silver. Compatibility views that feed Gold remain unimplemented until DE-06F and DE-07.

## Current Gold inputs

Gold KPI and export builders read the 30 current Silver tables. Independent validators consume the resulting analytical and scoring artifacts.

Machine-readable mapping: `config/contracts/silver/gold-compatibility.json`.

## Compatibility strategy

Use parallel Silver datasets:

1. Keep the existing Silver pipeline and Gold readers unchanged.
2. Implement Silver v2 from the Bronze reader.
3. Add compatibility views or legacy-shaped exports that project Silver v2 into the current Gold input shapes.
4. Independently validate evidence-4 results.
5. Cut Gold over only after DE-07 validation and owner approval.

This is the least disruptive approach. Compatibility views are preferred over rewriting Gold during DE-06.

## Mapping summary

| Legacy Silver | Proposed Silver | Gold consumer |
| --- | --- | --- |
| `workspace_snapshot` | `workspace_observation` | KPIs and exports |
| `report_snapshot` | `report_observation` | KPIs and exports |
| `model_snapshot` | `semantic_model_observation` | KPIs and exports |
| `fabric_workspace_snapshot` | `workspace_observation` | KPIs |
| `fabric_item_snapshot` | `artifact_observation` | Exports |
| `capacity_snapshot` | `capacity_observation` | KPIs and exports |
| `gateway_snapshot` | `gateway_observation` | Exports |
| `user_snapshot` | `directory_principal_observation` | KPIs and exports |
| `license_detail` | `user_license_assignment` | KPIs |
| `access_assignment` | `workspace_role_assignment` | KPIs and exports |
| `access_extract` | `completeness_record` | KPIs |
| `activity_event` | `activity_event` plus classification | KPIs, exports, consumption |
| `refresh_attempt` | `refresh_event` | KPIs and exports |
| `refresh_extract` | `completeness_record` | KPIs |
| `ownership` | `ownership_assignment` | KPIs |
| `item_permission` | `artifact_permission_assignment` | KPIs |
| `content_lifecycle` | `content_lifecycle_observation` | KPIs |
| `freshness_requirement` | `freshness_requirement` | KPIs |
| `gateway_architecture` | `gateway_architecture_assignment` | KPIs |
| `gateway_interval` | `gateway_availability_interval` | KPIs |
| `incident` | `incident` | KPIs |
| `capacity_hour` | `capacity_utilization_observation` | KPIs |
| `license_expenditure` | `license_expenditure` | KPIs |
| `capacity_expenditure` | `capacity_expenditure` | KPIs |
| `workload_requirement` | `workload_requirement` | KPIs |
| `governance_exception` | `governance_exception` | KPIs |
| `approved_external_admin` | `approved_external_admin` | KPIs |
| `quarantine` | `quarantine_record` | Silver summary |
| `activity_coverage_day` | `activity_coverage_period` | KPIs |
| `ingestion_execution` | `transformation_run` | Operations |

## Historical requirement

Evidence-4 expected results remain unchanged:

- 19,932 canonical activity events
- 2,881 refresh records
- 44 snapshots
- 4,423 legacy replay manifests
- 5,133 versioned Bronze observations
- 19,997 deduplicated Silver activity records
- 176 KPI actual rows, 176 KPI score rows, 48 subject score rows, 8 platform assessment rows, 32 critical condition rows, 171 improvement opportunity rows
- December 15 score `71.64272297979521`
- Analytics hash `8F5E0ABED6E04A20F319BE7F561B0E9ED5D3507983D56AFB117DE94A0A084F59`
- Scoring hash `33D7B5526239ABB75F2BC3F1DA48130ABEA7A6B48D8F5A933BDEA2D3ACD4BF22`

The legacy Silver pipeline is not retired until compatibility is independently validated.
