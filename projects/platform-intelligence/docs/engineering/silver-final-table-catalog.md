# Silver final table catalog

This is the authoritative Silver catalog after DE-07A.1 targeted compatibility corrections. The original 85-table catalog was a design baseline. The catalog remains 89 tables. DE-07A.1 extended existing tables and did not add a table.

Transformation version: `silver-v2-de07a1-1`. Attribution rule version: `silver-attribution-de07a1-1`.

- Original catalog count: 85
- Final approved catalog count: 89
- Added tables: `observation_temporal_evidence`, `incident_observation`, `license_service_plan`, `principal_service_plan_observation`
- Removed or superseded tables: none. The timing sidecar remains a compatibility copy only.
- Extended schemas: capacity telemetry, report-model bindings, gateway intervals, license SKU and assignment, incident identity, legacy compatibility map

| Table | Domain | Grain | Primary key | Historical pattern | Historical rows | Metadata rows | Publication |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `activity_attribution` | activity | one attribution per event and target | attribution_id | versioned_derived | 39967 | 9 | published_or_sampled |
| `activity_classification` | activity | one classification per event and taxonomy version | classification_id | versioned_derived | 19997 | 6 | published_or_sampled |
| `activity_coverage_period` | activity | one coverage day | coverage_period_id | periodic_observation | 259 | 1 | published_or_sampled |
| `activity_event` | activity | one activity event | activity_event_id | immutable_event | 19997 | 6 | published_or_sampled |
| `activity_taxonomy` | activity | one operation classification rule | taxonomy_rule_id | versioned_reference | 31 | 31 | published_or_sampled |
| `adoption_target` | governance | one adoption target | adoption_target_id | effective_dated | 10 | 1 | published_or_sampled |
| `approved_external_admin` | access | one approved admin record | approved_admin_id | effective_dated | 1 | 1 | published_or_sampled |
| `artifact` | inventory | one row per artifact | artifact_key | identity | 76 | 25 | published_or_sampled |
| `artifact_observation` | inventory | one artifact observation | artifact_observation_id | append_observation | 4736 | 81 | published_or_sampled |
| `artifact_permission_assignment` | access | one artifact permission observation | permission_assignment_id | append_observation | 1418 | 57 | published_or_sampled |
| `capacity` | inventory | one row per capacity | capacity_key | identity | 4 | 2 | published_or_sampled |
| `capacity_expenditure` | capacity | one expenditure observation | capacity_expenditure_id | periodic_observation | 35 | 1 | published_or_sampled |
| `capacity_observation` | inventory | one capacity observation | capacity_observation_id | append_observation | 176 | 1 | published_or_sampled |
| `capacity_utilization_observation` | capacity | one capacity hour or telemetry observation | capacity_utilization_id | periodic_observation | 24480 | 1 | published_or_sampled |
| `completeness_record` | quality | one completeness record | completeness_id | append_only | 43217 | 274 | published_or_sampled |
| `content_lifecycle_observation` | governance | one lifecycle observation | lifecycle_observation_id | append_observation | 76 | 1 | published_or_sampled |
| `data_quality_issue` | quality | one issue | issue_id | append_only | 44 | 24 | published_or_sampled |
| `directory_principal` | identity | one row per principal | principal_key | identity | 18 | 7 | published_or_sampled |
| `directory_principal_observation` | identity | one principal observation | principal_observation_id | append_observation | 792 | 7 | published_or_sampled |
| `employment_status_observation` | identity | one employment observation | employment_observation_id | effective_dated | 0 | 0 | published_or_sampled |
| `evidence_lineage` | quality | one lineage record | lineage_id | append_only | 5133 | 122 | published_or_sampled |
| `expression_dependency` | relationships | one dependency observation | dependency_id | append_observation | 0 | 294 | published_or_sampled |
| `freshness_requirement` | governance | one freshness requirement | freshness_requirement_id | effective_dated | 28 | 1 | published_or_sampled |
| `gateway` | operations | one row per gateway | gateway_key | identity | 2 | 1 | published_or_sampled |
| `gateway_architecture_assignment` | operations | one architecture assignment | architecture_assignment_id | effective_dated | 28 | 1 | published_or_sampled |
| `gateway_availability_interval` | operations | one availability interval | gateway_interval_id | periodic_observation | 12432 | 1 | published_or_sampled |
| `gateway_observation` | operations | one gateway observation | gateway_observation_id | append_observation | 88 | 0 | published_or_sampled |
| `governance_exception` | governance | one exception record | exception_id | effective_dated | 9 | 1 | published_or_sampled |
| `governance_policy` | governance | one policy version | policy_id | versioned_reference | 1 | 1 | published_or_sampled |
| `group_membership_observation` | identity | one membership observation | membership_observation_id | append_observation | 0 | 8 | published_or_sampled |
| `incident` | governance | one incident | incident_id | immutable_event | 20 | 1 | published_or_sampled |
| `incident_observation` | governance | one incident observation | incident_observation_id | append_observation | 20 | 1 | published_or_sampled |
| `legacy_silver_compat_map` | quality | one compatibility mapping | compat_map_id | versioned_reference | 64 | 36 | published_or_sampled |
| `license_expenditure` | licensing | one expenditure observation | license_expenditure_id | periodic_observation | 9 | 1 | published_or_sampled |
| `license_service_plan` | licensing | one SKU service plan observation | service_plan_observation_id | append_observation | 0 | 0 | published_or_sampled |
| `license_sku` | licensing | one SKU observation | sku_observation_id | append_observation | 44 | 1 | published_or_sampled |
| `model_calculation_group` | model_structure | one row per calculation group | calculation_group_key | identity | 0 | 7 | published_or_sampled |
| `model_calculation_item` | model_structure | one calculation item observation | calculation_item_id | append_observation | 0 | 35 | published_or_sampled |
| `model_column` | model_structure | one row per column | column_key | identity | 0 | 112 | published_or_sampled |
| `model_column_observation` | model_structure | one column observation | column_observation_id | append_observation | 0 | 193 | published_or_sampled |
| `model_column_permission` | model_structure | one column permission observation | column_permission_id | append_observation | 0 | 16 | published_or_sampled |
| `model_data_source` | model_structure | one data source observation | data_source_id | append_observation | 0 | 74 | restricted_not_published |
| `model_expression` | model_structure | one expression observation | expression_id | append_observation | 0 | 248 | restricted_not_published |
| `model_hierarchy` | model_structure | one hierarchy observation | hierarchy_id | append_observation | 0 | 7 | published_or_sampled |
| `model_measure` | model_structure | one row per measure | measure_key | identity | 0 | 42 | published_or_sampled |
| `model_measure_observation` | model_structure | one measure observation | measure_observation_id | append_observation | 0 | 87 | published_or_sampled |
| `model_partition` | model_structure | one row per partition | partition_key | identity | 0 | 43 | published_or_sampled |
| `model_partition_observation` | model_structure | one partition observation | partition_observation_id | append_observation | 0 | 59 | published_or_sampled |
| `model_relationship` | model_structure | one row per model relationship | model_relationship_key | identity | 0 | 21 | published_or_sampled |
| `model_relationship_observation` | model_structure | one relationship observation | model_relationship_observation_id | append_observation | 0 | 39 | published_or_sampled |
| `model_role` | model_structure | one role observation | role_id | append_observation | 0 | 24 | published_or_sampled |
| `model_table` | model_structure | one row per model table | table_key | identity | 0 | 42 | published_or_sampled |
| `model_table_observation` | model_structure | one table observation | table_observation_id | append_observation | 0 | 72 | published_or_sampled |
| `model_table_permission` | model_structure | one table permission observation | table_permission_id | append_observation | 0 | 40 | published_or_sampled |
| `observation_temporal_evidence` | quality | one temporal evidence row per observation | temporal_evidence_id | append_observation | 5133 | 122 | published_or_sampled |
| `ownership_assignment` | access | one ownership observation | ownership_assignment_id | effective_dated | 78 | 1 | published_or_sampled |
| `parser_outcome` | quality | one parser outcome | parser_outcome_id | append_only | 0 | 44 | published_or_sampled |
| `principal_service_plan_observation` | licensing | one principal SKU service plan observation | principal_service_plan_id | append_observation | 528 | 3 | published_or_sampled |
| `quarantine_record` | quality | one quarantined record | quarantine_id | append_only | 0 | 0 | published_or_sampled |
| `refresh_event` | operations | one refresh event | refresh_event_id | immutable_event | 2881 | 6 | published_or_sampled |
| `refreshable_observation` | operations | one refreshable observation | refreshable_observation_id | append_observation | 0 | 9 | published_or_sampled |
| `relationship_edge` | relationships | one relationship observation | relationship_edge_id | append_observation | 7244 | 840 | published_or_sampled |
| `report` | report_structure | one row per report | report_key | identity | 48 | 13 | published_or_sampled |
| `report_bookmark` | report_structure | one bookmark observation | bookmark_id | append_observation | 0 | 0 | published_or_sampled |
| `report_definition_observation` | report_structure | one definition observation | report_definition_observation_id | append_observation | 0 | 15 | published_or_sampled |
| `report_filter` | report_structure | one filter observation | filter_id | append_observation | 0 | 96 | published_or_sampled |
| `report_model_binding` | relationships | one binding observation | binding_id | append_observation | 2740 | 49 | published_or_sampled |
| `report_observation` | report_structure | one report observation | report_observation_id | append_observation | 2740 | 40 | published_or_sampled |
| `report_page` | report_structure | one row per report page | page_key | identity | 0 | 41 | published_or_sampled |
| `report_page_observation` | report_structure | one page observation | page_observation_id | append_observation | 0 | 41 | published_or_sampled |
| `report_sort` | report_structure | one sort observation | sort_id | append_observation | 0 | 48 | published_or_sampled |
| `report_visual` | report_structure | one row per visual | visual_key | identity | 0 | 49 | published_or_sampled |
| `report_visual_field_reference` | report_structure | one visual field reference observation | field_reference_id | append_observation | 0 | 80 | published_or_sampled |
| `report_visual_observation` | report_structure | one visual observation | visual_observation_id | append_observation | 0 | 49 | published_or_sampled |
| `semantic_model` | model_structure | one row per semantic model | model_key | identity | 28 | 9 | published_or_sampled |
| `semantic_model_definition_observation` | model_structure | one definition observation | model_definition_observation_id | append_observation | 0 | 29 | restricted_not_published |
| `semantic_model_observation` | model_structure | one model observation | model_observation_id | append_observation | 1996 | 37 | published_or_sampled |
| `source_conflict` | quality | one conflict record | conflict_id | append_only | 1 | 2 | published_or_sampled |
| `tenant` | inventory | one row per tenant | tenant_id | identity | 1 | 1 | published_or_sampled |
| `tenant_setting_observation` | inventory | one tenant setting observation | tenant_setting_observation_id | append_observation | 0 | 6 | published_or_sampled |
| `transformation_run` | quality | one transformation run | transformation_run_id | append_only | 1 | 1 | published_or_sampled |
| `unresolved_principal` | identity | one unresolved principal reference | unresolved_principal_id | append_observation | 44 | 1 | published_or_sampled |
| `unresolved_reference` | relationships | one unresolved reference | unresolved_reference_id | append_observation | 1370 | 8 | published_or_sampled |
| `user_license_assignment` | licensing | one user-SKU assignment observation | license_assignment_id | append_observation | 528 | 3 | published_or_sampled |
| `workload_requirement` | licensing | one workload requirement | workload_requirement_id | effective_dated | 23 | 1 | published_or_sampled |
| `workspace` | inventory | one row per workspace | workspace_key | identity | 24 | 3 | published_or_sampled |
| `workspace_capacity_assignment` | relationships | one assignment observation | assignment_id | append_observation | 2112 | 9 | published_or_sampled |
| `workspace_observation` | inventory | one workspace observation | workspace_observation_id | append_observation | 2112 | 9 | published_or_sampled |
| `workspace_role_assignment` | access | one workspace role observation | role_assignment_id | append_observation | 2189 | 16 | published_or_sampled |

## Column contracts

Machine-readable column definitions, types, units, and null semantics are in `config/contracts/silver/column-schemas.json`.
Keys and relationships are in `entity-keys.json` and `relationships.json`.

## Known limitations

- Historical replay does not include report or semantic-model definition acquisition.
- Unattended `graph.license_details` remains unsupported. Historical replay evidence is standardized as legacy compatibility.
- Metadata and historical subscribed SKU payloads do not include service plans. Integration fixtures do.
- CU-seconds are preserved only when the source supplies them.
- Restricted expressions remain unpublished.
