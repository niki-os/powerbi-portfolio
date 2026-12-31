# Silver table catalog

Status: approved architecture. DE-06B through DE-06E implemented the tables assigned to those phases. `legacy_silver_compat_map` remains assigned to DE-06F.

Machine-readable catalog: `config/contracts/silver/table-catalog.json`.

Proposed table count: 85.

| Table | Domain | Grain | Primary key | Historical pattern | Phase | Classification |
| --- | --- | --- | --- | --- | --- | --- |
| `tenant` | inventory | one row per tenant | `tenant_id` | identity | DE-06B | standardized_entity |
| `capacity` | inventory | one row per capacity | `capacity_key` | identity | DE-06B | standardized_entity |
| `capacity_observation` | inventory | one capacity observation | `capacity_observation_id` | append_observation | DE-06B | entity_observation |
| `workspace` | inventory | one row per workspace | `workspace_key` | identity | DE-06B | standardized_entity |
| `workspace_observation` | inventory | one workspace observation | `workspace_observation_id` | append_observation | DE-06B | entity_observation |
| `artifact` | inventory | one row per artifact | `artifact_key` | identity | DE-06B | standardized_entity |
| `artifact_observation` | inventory | one artifact observation | `artifact_observation_id` | append_observation | DE-06B | entity_observation |
| `directory_principal` | identity | one row per principal | `principal_key` | identity | DE-06B | standardized_entity |
| `directory_principal_observation` | identity | one principal observation | `principal_observation_id` | append_observation | DE-06B | entity_observation |
| `group_membership_observation` | identity | one membership observation | `membership_observation_id` | append_observation | DE-06B | relationship |
| `employment_status_observation` | identity | one employment observation | `employment_observation_id` | effective_dated | DE-06E | entity_observation |
| `unresolved_principal` | identity | one unresolved principal reference | `unresolved_principal_id` | append_observation | DE-06B | data_quality_record |
| `workspace_role_assignment` | access | one workspace role observation | `role_assignment_id` | append_observation | DE-06B | relationship |
| `artifact_permission_assignment` | access | one artifact permission observation | `permission_assignment_id` | append_observation | DE-06B | relationship |
| `ownership_assignment` | access | one ownership observation | `ownership_assignment_id` | effective_dated | DE-06E | relationship |
| `approved_external_admin` | access | one approved admin record | `approved_admin_id` | effective_dated | DE-06E | reference_dataset |
| `governance_exception` | governance | one exception record | `exception_id` | effective_dated | DE-06E | reference_dataset |
| `report` | report_structure | one row per report | `report_key` | identity | DE-06B | standardized_entity |
| `report_observation` | report_structure | one report observation | `report_observation_id` | append_observation | DE-06B | entity_observation |
| `report_definition_observation` | report_structure | one definition observation | `report_definition_observation_id` | append_observation | DE-06C | entity_observation |
| `report_page` | report_structure | one row per report page | `page_key` | identity | DE-06C | standardized_entity |
| `report_page_observation` | report_structure | one page observation | `page_observation_id` | append_observation | DE-06C | entity_observation |
| `report_visual` | report_structure | one row per visual | `visual_key` | identity | DE-06C | standardized_entity |
| `report_visual_observation` | report_structure | one visual observation | `visual_observation_id` | append_observation | DE-06C | entity_observation |
| `report_visual_field_reference` | report_structure | one visual field reference observation | `field_reference_id` | append_observation | DE-06C | relationship |
| `report_filter` | report_structure | one filter observation | `filter_id` | append_observation | DE-06C | entity_observation |
| `report_sort` | report_structure | one sort observation | `sort_id` | append_observation | DE-06C | entity_observation |
| `report_bookmark` | report_structure | one bookmark observation | `bookmark_id` | append_observation | DE-06C | entity_observation |
| `semantic_model` | model_structure | one row per semantic model | `model_key` | identity | DE-06B | standardized_entity |
| `semantic_model_observation` | model_structure | one model observation | `model_observation_id` | append_observation | DE-06B | entity_observation |
| `semantic_model_definition_observation` | model_structure | one definition observation | `model_definition_observation_id` | append_observation | DE-06C | entity_observation |
| `model_table` | model_structure | one row per model table | `table_key` | identity | DE-06C | standardized_entity |
| `model_table_observation` | model_structure | one table observation | `table_observation_id` | append_observation | DE-06C | entity_observation |
| `model_column` | model_structure | one row per column | `column_key` | identity | DE-06C | standardized_entity |
| `model_column_observation` | model_structure | one column observation | `column_observation_id` | append_observation | DE-06C | entity_observation |
| `model_measure` | model_structure | one row per measure | `measure_key` | identity | DE-06C | standardized_entity |
| `model_measure_observation` | model_structure | one measure observation | `measure_observation_id` | append_observation | DE-06C | entity_observation |
| `model_relationship` | model_structure | one row per model relationship | `model_relationship_key` | identity | DE-06C | relationship |
| `model_relationship_observation` | model_structure | one relationship observation | `model_relationship_observation_id` | append_observation | DE-06C | entity_observation |
| `model_partition` | model_structure | one row per partition | `partition_key` | identity | DE-06C | standardized_entity |
| `model_partition_observation` | model_structure | one partition observation | `partition_observation_id` | append_observation | DE-06C | entity_observation |
| `model_expression` | model_structure | one expression observation | `expression_id` | append_observation | DE-06C | entity_observation |
| `model_calculation_group` | model_structure | one row per calculation group | `calculation_group_key` | identity | DE-06C | standardized_entity |
| `model_calculation_item` | model_structure | one calculation item observation | `calculation_item_id` | append_observation | DE-06C | entity_observation |
| `model_hierarchy` | model_structure | one hierarchy observation | `hierarchy_id` | append_observation | DE-06C | entity_observation |
| `model_role` | model_structure | one role observation | `role_id` | append_observation | DE-06C | entity_observation |
| `model_table_permission` | model_structure | one table permission observation | `table_permission_id` | append_observation | DE-06C | entity_observation |
| `model_column_permission` | model_structure | one column permission observation | `column_permission_id` | append_observation | DE-06C | entity_observation |
| `model_data_source` | model_structure | one data source observation | `data_source_id` | append_observation | DE-06C | entity_observation |
| `workspace_capacity_assignment` | relationships | one assignment observation | `assignment_id` | append_observation | DE-06D | relationship |
| `report_model_binding` | relationships | one binding observation | `binding_id` | append_observation | DE-06D | relationship |
| `relationship_edge` | relationships | one relationship observation | `relationship_edge_id` | append_observation | DE-06D | relationship |
| `unresolved_reference` | relationships | one unresolved reference | `unresolved_reference_id` | append_observation | DE-06D | data_quality_record |
| `expression_dependency` | relationships | one dependency observation | `dependency_id` | append_observation | DE-06D | relationship |
| `activity_event` | activity | one activity event | `activity_event_id` | immutable_event | DE-06E | operational_event |
| `activity_classification` | activity | one classification per event and taxonomy version | `classification_id` | versioned_derived | DE-06E | derived_classification |
| `activity_attribution` | activity | one attribution per event and target | `attribution_id` | versioned_derived | DE-06E | relationship |
| `activity_coverage_period` | activity | one coverage day | `coverage_period_id` | periodic_observation | DE-06E | periodic_observation |
| `activity_taxonomy` | activity | one operation classification rule | `taxonomy_rule_id` | versioned_reference | DE-06E | reference_dataset |
| `refresh_event` | operations | one refresh event | `refresh_event_id` | immutable_event | DE-06E | operational_event |
| `refreshable_observation` | operations | one refreshable observation | `refreshable_observation_id` | append_observation | DE-06E | periodic_observation |
| `gateway` | operations | one row per gateway | `gateway_key` | identity | DE-06E | standardized_entity |
| `gateway_observation` | operations | one gateway observation | `gateway_observation_id` | append_observation | DE-06E | entity_observation |
| `gateway_availability_interval` | operations | one availability interval | `gateway_interval_id` | periodic_observation | DE-06E | periodic_observation |
| `gateway_architecture_assignment` | operations | one architecture assignment | `architecture_assignment_id` | effective_dated | DE-06E | reference_dataset |
| `capacity_utilization_observation` | capacity | one capacity hour or telemetry observation | `capacity_utilization_id` | periodic_observation | DE-06E | periodic_observation |
| `license_sku` | licensing | one SKU observation | `sku_observation_id` | append_observation | DE-06E | reference_dataset |
| `user_license_assignment` | licensing | one user-SKU assignment observation | `license_assignment_id` | append_observation | DE-06E | entity_observation |
| `license_expenditure` | licensing | one expenditure observation | `license_expenditure_id` | periodic_observation | DE-06E | periodic_observation |
| `capacity_expenditure` | capacity | one expenditure observation | `capacity_expenditure_id` | periodic_observation | DE-06E | periodic_observation |
| `workload_requirement` | licensing | one workload requirement | `workload_requirement_id` | effective_dated | DE-06E | reference_dataset |
| `governance_policy` | governance | one policy version | `policy_id` | versioned_reference | DE-06E | reference_dataset |
| `content_lifecycle_observation` | governance | one lifecycle observation | `lifecycle_observation_id` | append_observation | DE-06E | entity_observation |
| `freshness_requirement` | governance | one freshness requirement | `freshness_requirement_id` | effective_dated | DE-06E | reference_dataset |
| `incident` | governance | one incident | `incident_id` | immutable_event | DE-06E | operational_event |
| `adoption_target` | governance | one adoption target | `adoption_target_id` | effective_dated | DE-06E | reference_dataset |
| `tenant_setting_observation` | inventory | one tenant setting observation | `tenant_setting_observation_id` | append_observation | DE-06E | entity_observation |
| `evidence_lineage` | quality | one lineage record | `lineage_id` | append_only | DE-06B | provenance_record |
| `parser_outcome` | quality | one parser outcome | `parser_outcome_id` | append_only | DE-06C | data_quality_record |
| `source_conflict` | quality | one conflict record | `conflict_id` | append_only | DE-06D | data_quality_record |
| `completeness_record` | quality | one completeness record | `completeness_id` | append_only | DE-06B | data_quality_record |
| `data_quality_issue` | quality | one issue | `issue_id` | append_only | DE-06B | data_quality_record |
| `transformation_run` | quality | one transformation run | `transformation_run_id` | append_only | DE-06B | provenance_record |
| `quarantine_record` | quality | one quarantined record | `quarantine_id` | append_only | DE-06E | data_quality_record |
| `legacy_silver_compat_map` | quality | one compatibility mapping | `compat_map_id` | versioned_reference | DE-06F | reference_dataset |

## Counts by domain

- access: 4
- activity: 5
- capacity: 2
- governance: 6
- identity: 5
- inventory: 8
- licensing: 4
- model_structure: 21
- operations: 6
- quality: 8
- relationships: 5
- report_structure: 11

## Publication

Every approved table has a publication disposition of related-key CSV after the implementing phase produces actual transformed rows. DE-06B through DE-06E published eligible implemented tables under `sample-data/silver/`. Restricted DE-06C tables remain unpublished. `legacy_silver_compat_map` remains unpublished until DE-06F.
