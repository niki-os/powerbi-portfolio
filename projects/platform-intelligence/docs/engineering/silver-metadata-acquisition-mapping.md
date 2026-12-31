# Metadata acquisition to Silver mapping

Acquisition coverage remains 84 of 97. Silver design coverage is not acquisition coverage.

DE-06B implemented inventory, identity, and access attributes. DE-06C implemented and independently validated the assigned structural attributes. DE-06D implemented binding, capacity assignment, upstream lineage, and focused parsed dependency attributes.

| Attribute | Acquisition status | Source | Proposed table | Proposed column | Standardization status | Phase |
| --- | --- | --- | --- | --- | --- | --- |
| `tenant.capacity.id` | acquired_if_returned | `powerbi.capacities` | `capacity` | `capacity_id` | standardization_independently_validated | DE-06B |
| `tenant.setting.record` | not_implemented | `fabric.tenant_settings` | `tenant_setting_observation` | `setting_name` | deferred | deferred |
| `tenant.domain.id` | not_implemented | `proposed.fabric.admin_domains` | `workspace_observation` | `domain_id` | deferred | deferred |
| `tenant.pipeline.id` | not_implemented | `proposed.powerbi.deployment_pipelines` | `artifact` | `artifact_id` | deferred | deferred |
| `workspace.id` | acquired | `powerbi.workspace_scanner` | `workspace` | `workspace_id` | standardization_independently_validated | DE-06B |
| `workspace.name` | acquired | `powerbi.workspace_scanner` | `workspace_observation` | `workspace_name` | standardization_independently_validated | DE-06B |
| `workspace.type` | acquired | `powerbi.workspace_scanner` | `workspace_observation` | `workspace_type` | standardization_independently_validated | DE-06B |
| `workspace.state` | acquired | `powerbi.workspace_scanner` | `workspace_observation` | `workspace_state` | standardization_independently_validated | DE-06B |
| `workspace.capacity_id` | acquired | `powerbi.workspace_scanner` | `workspace_observation` | `capacity_id` | standardization_independently_validated | DE-06B |
| `workspace.description` | acquired_if_returned | `powerbi.workspace_scanner` | `workspace_observation` | `workspace_description` | standardization_independently_validated | DE-06B |
| `workspace.domain_id` | acquired | `fabric.admin_workspaces` | `workspace_observation` | `domain_id` | standardization_independently_validated | DE-06B |
| `workspace.access.role` | acquired | `powerbi.workspace_access` | `workspace_role_assignment` | `workspace_role` | standardization_independently_validated | DE-06B |
| `report.id` | acquired | `powerbi.workspace_scanner` | `report` | `report_id` | standardization_independently_validated | DE-06B |
| `report.name` | acquired | `powerbi.workspace_scanner` | `report_observation` | `report_name` | standardization_independently_validated | DE-06B |
| `report.dataset_id` | acquired | `powerbi.workspace_scanner` | `report_observation` | `dataset_id` | standardization_independently_validated | DE-06B |
| `report.created_datetime` | acquired | `powerbi.workspace_scanner` | `report_observation` | `created_at` | standardization_independently_validated | DE-06B |
| `report.modified_by` | acquired | `powerbi.workspace_scanner` | `report_observation` | `modified_by` | standardization_independently_validated | DE-06B |
| `report.dataset_workspace_id` | acquired_if_returned | `powerbi.workspace_scanner` | `report_observation` | `dataset_workspace_id` | standardization_independently_validated | DE-06B |
| `report.format` | acquired_if_returned | `powerbi.workspace_scanner` | `report_observation` | `report_format` | standardization_independently_validated | DE-06B |
| `report.endorsement` | acquired_if_returned | `powerbi.workspace_scanner` | `report_observation` | `endorsement` | standardization_independently_validated | DE-06B |
| `report.user.access_right` | acquired_if_returned | `powerbi.workspace_scanner` | `artifact_permission_assignment` | `access_right` | standardization_independently_validated | DE-06B |
| `report.web_url` | not_implemented | `powerbi.admin_reports` | `report_observation` | `web_url` | deferred | deferred |
| `report_page.name` | acquired_if_returned | `fabric.report_definition` | `report_page` | `page_name` | standardization_independently_validated | DE-06C |
| `report_page.display_name` | acquired_if_returned | `fabric.report_definition` | `report_page_observation` | `page_display_name` | standardization_independently_validated | DE-06C |
| `report_page.order` | acquired_if_returned | `fabric.report_definition` | `report_page_observation` | `page_order` | standardization_independently_validated | DE-06C |
| `report_page.hidden` | acquired_if_returned | `fabric.report_definition` | `report_page_observation` | `visibility_state` | standardization_independently_validated | DE-06C |
| `report_page.width` | acquired_if_returned | `fabric.report_definition` | `report_page_observation` | `page_width` | standardization_independently_validated | DE-06C |
| `report_page.height` | acquired_if_returned | `fabric.report_definition` | `report_page_observation` | `page_height` | standardization_independently_validated | DE-06C |
| `report_page.filters` | acquired_if_returned | `fabric.report_definition` | `report_filter` | `filter_id` | standardization_independently_validated | DE-06C |
| `report_visual.name` | acquired_if_returned | `fabric.report_definition` | `report_visual` | `visual_name` | standardization_independently_validated | DE-06C |
| `report_visual.visual_type` | acquired_if_returned | `fabric.report_definition` | `report_visual_observation` | `visual_type` | standardization_independently_validated | DE-06C |
| `report_visual.position` | acquired_if_returned | `fabric.report_definition` | `report_visual_observation` | `position_x` | standardization_independently_validated | DE-06C |
| `report_visual.field_bindings` | acquired_if_returned | `fabric.report_definition` | `report_visual_field_reference` | `query_ref` | standardization_independently_validated | DE-06C |
| `report_visual.filters` | acquired_if_returned | `fabric.report_definition` | `report_filter` | `filter_id` | standardization_independently_validated | DE-06C |
| `report_visual.sort` | acquired_if_returned | `fabric.report_definition` | `report_sort` | `sort_id` | standardization_independently_validated | DE-06C |
| `report_visual.conditional_formatting` | not_implemented | `proposed.fabric.report_definition` | `report_visual_observation` | `visual_type` | deferred | deferred |
| `semantic_model.id` | acquired | `powerbi.workspace_scanner` | `semantic_model` | `model_id` | standardization_independently_validated | DE-06B |
| `semantic_model.name` | acquired | `powerbi.workspace_scanner` | `semantic_model_observation` | `model_name` | standardization_independently_validated | DE-06B |
| `semantic_model.configured_by` | acquired | `powerbi.workspace_scanner` | `semantic_model_observation` | `configured_by` | standardization_independently_validated | DE-06B |
| `semantic_model.target_storage_mode` | acquired_if_returned | `powerbi.workspace_scanner` | `semantic_model_observation` | `target_storage_mode` | standardization_independently_validated | DE-06B |
| `semantic_model.schema_retrieval_error` | acquired_if_returned | `powerbi.workspace_scanner` | `semantic_model_observation` | `schema_retrieval_error` | standardization_independently_validated | DE-06B |
| `semantic_model.refresh.is_refreshable` | not_implemented | `powerbi.admin_datasets` | `semantic_model_observation` | `is_refreshable` | deferred | deferred |
| `table.name` | acquired_if_returned | `powerbi.workspace_scanner` | `model_table` | `table_name` | standardization_independently_validated | DE-06C |
| `table.is_hidden` | acquired_if_returned | `powerbi.workspace_scanner` | `model_table_observation` | `is_hidden` | standardization_independently_validated | DE-06C |
| `table.source_expression` | acquired_if_returned | `powerbi.workspace_scanner` | `model_expression` | `expression_text` | standardization_independently_validated | DE-06C |
| `column.name` | acquired_if_returned | `powerbi.workspace_scanner` | `model_column` | `column_name` | standardization_independently_validated | DE-06C |
| `column.data_type` | acquired_if_returned | `powerbi.workspace_scanner` | `model_column_observation` | `data_type` | standardization_independently_validated | DE-06C |
| `column.is_hidden` | acquired_if_returned | `powerbi.workspace_scanner` | `model_column_observation` | `is_hidden` | standardization_independently_validated | DE-06C |
| `column.expression` | acquired_if_returned | `fabric.semantic_model_definition` | `model_expression` | `expression_text` | standardization_independently_validated | DE-06C |
| `measure.name` | acquired_if_returned | `powerbi.workspace_scanner` | `model_measure` | `measure_name` | standardization_independently_validated | DE-06C |
| `measure.expression` | acquired_if_returned | `powerbi.workspace_scanner` | `model_expression` | `expression_text` | standardization_independently_validated | DE-06C |
| `measure.description` | acquired_if_returned | `powerbi.workspace_scanner` | `model_measure_observation` | `measure_description` | standardization_independently_validated | DE-06C |
| `measure.display_folder` | acquired_if_returned | `fabric.semantic_model_definition` | `model_measure_observation` | `display_folder` | standardization_independently_validated | DE-06C |
| `measure.dynamic_format_string` | acquired_if_returned | `fabric.semantic_model_definition` | `model_expression` | `expression_text` | standardization_independently_validated | DE-06C |
| `relationship.definition` | acquired_if_returned | `powerbi.workspace_scanner` | `model_relationship` | `relationship_name` | standardization_independently_validated | DE-06C |
| `relationship.from_column` | acquired_if_returned | `fabric.semantic_model_definition` | `model_relationship_observation` | `from_column_key` | standardization_independently_validated | DE-06C |
| `calculation_group.name` | acquired_if_returned | `fabric.semantic_model_definition` | `model_calculation_group` | `calculation_group_name` | standardization_independently_validated | DE-06C |
| `calculation_item.expression` | acquired_if_returned | `fabric.semantic_model_definition` | `model_expression` | `expression_text` | standardization_independently_validated | DE-06C |
| `hierarchy.name` | acquired_if_returned | `fabric.semantic_model_definition` | `model_hierarchy` | `hierarchy_name` | standardization_independently_validated | DE-06C |
| `perspective.name` | not_implemented | `proposed.fabric.semantic_model_definition` | `model_table` | `table_name` | deferred | deferred |
| `named_expression.expression` | acquired_if_returned | `fabric.semantic_model_definition` | `model_expression` | `expression_text` | standardization_independently_validated | DE-06C |
| `role.filter_expression` | acquired_if_returned | `fabric.semantic_model_definition` | `model_expression` | `expression_text` | standardization_independently_validated | DE-06C |
| `semantic_model.shared_expression` | acquired_if_returned | `powerbi.workspace_scanner` | `model_expression` | `expression_text` | standardization_independently_validated | DE-06C |
| `semantic_model.role.name` | acquired_if_returned | `powerbi.workspace_scanner` | `model_role` | `role_name` | standardization_independently_validated | DE-06C |
| `data_source.connection_details` | acquired_if_returned | `powerbi.workspace_scanner` | `model_data_source` | `connection_details` | standardization_independently_validated | DE-06C |
| `dependency.upstream_dataflow` | acquired_if_returned | `powerbi.workspace_scanner` | `relationship_edge` | `target_reference` | standardization_independently_validated | DE-06D |
| `dependency.upstream_dataset` | acquired_if_returned | `powerbi.workspace_scanner` | `relationship_edge` | `target_reference` | standardization_implemented_incomplete | DE-06D |
| `fabric_artifact.item.id` | acquired | `fabric.items` | `artifact` | `artifact_id` | standardization_independently_validated | DE-06B |
| `fabric_artifact.notebook.definition` | not_implemented | `proposed.fabric.item_definition` | `artifact` | `artifact_id` | deferred | deferred |
| `usage.activity.operation` | acquired | `powerbi.activity_events` | `activity_event` | `operation_name` | standardization_independently_validated | DE-06E |
| `usage.field.consumed` | not_applicable | `unresolved` | `activity_event` | `operation_name` | excluded | DE-06B |
| `dependency.dax.parsed` | not_implemented | `derived.dax_parser` | `expression_dependency` | `target_reference` | standardization_independently_validated_subset | DE-06D |
| `xmla.calculation_dependency` | not_implemented | `proposed.xmla.semantic_model_metadata` | `expression_dependency` | `target_reference` | deferred | deferred |
| `tenant.capacity.sku` | acquired | `powerbi.capacities` | `capacity_observation` | `sku_name` | standardization_independently_validated | DE-06B |
| `workspace.is_on_dedicated_capacity` | acquired_if_returned | `powerbi.workspace_scanner` | `workspace_observation` | `is_on_dedicated_capacity` | standardization_independently_validated | DE-06B |
| `workspace.tags` | acquired_if_returned | `fabric.admin_workspaces` | `workspace_observation` | `workspace_tags` | standardization_independently_validated | DE-06B |
| `report.report_type` | acquired_if_returned | `powerbi.workspace_scanner` | `report_observation` | `report_type` | standardization_independently_validated | DE-06B |
| `report.sensitivity_label` | acquired_if_returned | `powerbi.workspace_scanner` | `report_observation` | `sensitivity_label` | standardization_independently_validated | DE-06B |
| `report.created_by` | acquired_if_returned | `powerbi.workspace_scanner` | `report_observation` | `created_by` | standardization_independently_validated | DE-06B |
| `report.definition.parts` | acquired_if_returned | `fabric.report_definition` | `report_definition_observation` | `definition_format` | standardization_independently_validated | DE-06C |
| `report.bookmark.definition` | not_implemented | `proposed.fabric.report_definition` | `report_bookmark` | `bookmark_name` | deferred | deferred |
| `semantic_model.description` | acquired_if_returned | `powerbi.workspace_scanner` | `semantic_model_observation` | `model_description` | standardization_independently_validated | DE-06B |
| `semantic_model.schema_may_not_be_up_to_date` | acquired_if_returned | `powerbi.workspace_scanner` | `semantic_model_observation` | `schema_may_not_be_up_to_date` | standardization_independently_validated | DE-06B |
| `semantic_model.definition.parts` | acquired_if_returned | `fabric.semantic_model_definition` | `semantic_model_definition_observation` | `definition_format` | standardization_independently_validated | DE-06C |
| `table.description` | acquired_if_returned | `powerbi.workspace_scanner` | `model_table_observation` | `table_description` | standardization_independently_validated | DE-06C |
| `table.partition.mode` | acquired_if_returned | `fabric.semantic_model_definition` | `model_partition_observation` | `partition_mode` | standardization_independently_validated | DE-06C |
| `column.format_string` | acquired_if_returned | `powerbi.workspace_scanner` | `model_column_observation` | `format_string` | standardization_independently_validated | DE-06C |
| `column.source_column` | acquired_if_returned | `fabric.semantic_model_definition` | `model_column_observation` | `source_column` | standardization_independently_validated | DE-06C |
| `measure.format_string` | acquired_if_returned | `powerbi.workspace_scanner` | `model_measure_observation` | `format_string` | standardization_independently_validated | DE-06C |
| `measure.is_hidden` | acquired_if_returned | `powerbi.workspace_scanner` | `model_measure_observation` | `is_hidden` | standardization_independently_validated | DE-06C |
| `relationship.cardinality` | acquired_if_returned | `fabric.semantic_model_definition` | `model_relationship_observation` | `from_cardinality` | standardization_independently_validated | DE-06C |
| `data_source.gateway_id` | acquired_if_returned | `powerbi.workspace_scanner` | `model_data_source` | `gateway_id` | standardization_independently_validated | DE-06C |
| `dataflow.id` | acquired_if_returned | `powerbi.workspace_scanner` | `artifact` | `artifact_id` | standardization_independently_validated | DE-06B |
| `fabric_artifact.lakehouse.inventory` | acquired | `fabric.items` | `artifact` | `artifact_id` | standardization_independently_validated | DE-06B |
| `workspace.git.connection` | not_implemented | `unresolved` | `workspace_observation` | `workspace_name` | deferred | deferred |
| `usage.refresh.history` | acquired | `powerbi.refresh_history` | `refresh_event` | `refresh_status` | standardization_independently_validated | DE-06E |
| `directory.user.id` | acquired | `graph.users` | `directory_principal` | `principal_id` | standardization_independently_validated | DE-06B |

- Standardization designed remaining: 0
- Deferred: 11
- Excluded: 1
- Standardization implemented: 85
- Standardization independently validated: 83 plus a documented DAX subset
- `usage.activity.operation` and `usage.refresh.history` were implemented in DE-06E and independently validated against Bronze activity and refresh identities in DE-06F
- `dependency.upstream_dataset` is implemented as an edge type when Scanner returns the relationship; the metadata baseline produced upstream dataflow edges and no upstream dataset edges
- `dependency.dax.parsed` remains unacquired as a source attribute; Silver derives a documented static subset
