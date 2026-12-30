# Deep metadata acquisition matrix

Research date: 29 December 2026.

This is the human-readable representation of `config/contracts/metadata-acquisition-matrix-1.json`. The JSON file is authoritative. The CSV is a filterable extract.

Related documents: [DE-04.1A research report](DE-04.1A-metadata-discovery.md), [interface assessment](metadata-interface-assessment.md), [authority and provenance](metadata-authority-and-provenance.md).

DE-04.1B update: Scanner detail attributes that were `not_requested` are now `acquired_if_returned` when the documented flag is enabled and the property is returned. Before: 34 currently covered attributes. After: 57. `usage.field.consumed` remains excluded. The DE-04.1A research baseline is preserved in `config/contracts/metadata-acquisition-matrix-1-research-baseline.json`. The DE-04.1B coverage snapshot is preserved in `config/contracts/metadata-acquisition-matrix-1-de041b-baseline.json`.

DE-04.1C update: 14 report-definition attributes that were independently present in acquired fictional PBIR evidence are now `acquired_if_returned`. Before: 57 currently covered. After: 71. Proposed additional remaining: 25. `report.bookmark.definition` and `report_visual.conditional_formatting` remain `not_implemented` because they were not independently validated. Get Pages remains unimplemented. Raw preservation is not Silver standardization. Simulator validation is not live tenant validation.

DE-04.1D update: 13 semantic-model definition attributes that were independently present in acquired fictional TMDL or TMSL evidence are now `acquired_if_returned`. Before: 71 currently covered. After: 84. Proposed additional remaining: 12. The denominator remains 97. `perspective.name` remains `not_implemented` because perspectives were not independently validated. `xmla.calculation_dependency` remains `not_implemented`. The DE-04.1C coverage snapshot is preserved in `config/contracts/metadata-acquisition-matrix-1-de041c-baseline.json`.

DE-04.1E update: fixture validation did not disprove any previously counted attribute. Final covered attributes remain 84 of 97. Proposed additional remaining: 12. `usage.field.consumed` remains excluded. The DE-04.1D coverage snapshot is preserved in `config/contracts/metadata-acquisition-matrix-1-de041d-baseline.json`. Remaining attribute dispositions are in `docs/engineering/de041e-evidence/remaining-attribute-dispositions.json`.

## Counting

Each attribute is counted once. Alternative sources are listed on the attribute and are not additional attributes. Proposed sources are not executable catalog entries.

Attributes cataloged: 97. Proposed sources: 8.

Unknown, unresolved, unsupported, and not-investigated values are explicit. Empty fields are not used.

## Proposed sources

| Proposed source | Interface | Service principal | Status |
| --- | --- | --- | --- |
| `proposed.powerbi.report_pages` | Power BI REST Get Pages In Group | unresolved | proposed |
| `proposed.fabric.report_definition` | Fabric Get Report Definition | supported_with_resource_permissions | implemented as `fabric.report_definition` |
| `proposed.fabric.semantic_model_definition` | Fabric Get Semantic Model Definition | supported_with_resource_permissions | implemented as `fabric.semantic_model_definition` |
| `proposed.fabric.item_definition` | Fabric Get Item Definition | unresolved | proposed |
| `proposed.fabric.admin_domains` | Fabric Admin List Domains | supported | proposed |
| `proposed.powerbi.deployment_pipelines` | Power BI Get Pipelines | unresolved | proposed |
| `proposed.xmla.semantic_model_metadata` | XMLA / DMV / TOM adapter | supported_with_capacity_or_licensing | proposed |
| `proposed.fabric.paginated_report_definition` | Fabric paginated report definition | unresolved | proposed |

## Attributes

| Attribute | Domain | Primary source | Direct/derived | Current extractor | Priority | Phase | SP | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `tenant.capacity.id` | tenant_platform | `powerbi.capacities` | direct_api_metadata | acquired_if_returned | P0 | already_implemented | supported_with_tenant_settings | high |
| `tenant.setting.record` | tenant_platform | `fabric.tenant_settings` | direct_api_metadata | not_implemented | P1 | DE-04.1E | supported | medium |
| `tenant.domain.id` | tenant_platform | `proposed.fabric.admin_domains` | direct_api_metadata | not_implemented | P1 | DE-04.1E | supported | high |
| `tenant.pipeline.id` | tenant_platform | `proposed.powerbi.deployment_pipelines` | direct_api_metadata | not_implemented | P2 | deferred | unresolved | unresolved |
| `workspace.id` | workspace | `powerbi.workspace_scanner` | direct_api_metadata | acquired | P0 | already_implemented | supported_with_tenant_settings | high |
| `workspace.name` | workspace | `powerbi.workspace_scanner` | direct_api_metadata | acquired | P0 | already_implemented | supported_with_tenant_settings | high |
| `workspace.type` | workspace | `powerbi.workspace_scanner` | direct_api_metadata | acquired | P0 | already_implemented | supported_with_tenant_settings | high |
| `workspace.state` | workspace | `powerbi.workspace_scanner` | direct_api_metadata | acquired | P0 | already_implemented | supported_with_tenant_settings | high |
| `workspace.capacity_id` | workspace | `powerbi.workspace_scanner` | direct_api_metadata | acquired | P0 | already_implemented | supported_with_tenant_settings | high |
| `workspace.description` | workspace | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P0 | already_implemented | supported_with_tenant_settings | high |
| `workspace.domain_id` | workspace | `fabric.admin_workspaces` | direct_api_metadata | acquired | P0 | already_implemented | supported | high |
| `workspace.access.role` | security | `powerbi.workspace_access` | direct_api_metadata | acquired | P0 | already_implemented | supported_with_tenant_settings | high |
| `report.id` | report | `powerbi.workspace_scanner` | direct_api_metadata | acquired | P0 | already_implemented | supported_with_tenant_settings | high |
| `report.name` | report | `powerbi.workspace_scanner` | direct_api_metadata | acquired | P0 | already_implemented | supported_with_tenant_settings | high |
| `report.dataset_id` | report | `powerbi.workspace_scanner` | direct_api_metadata | acquired | P0 | already_implemented | supported_with_tenant_settings | high |
| `report.created_datetime` | report | `powerbi.workspace_scanner` | direct_api_metadata | acquired | P0 | already_implemented | supported_with_tenant_settings | high |
| `report.modified_by` | report | `powerbi.workspace_scanner` | direct_api_metadata | acquired | P0 | already_implemented | supported_with_tenant_settings | high |
| `report.dataset_workspace_id` | report | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P1 | DE-04.1B | supported_with_tenant_settings | high |
| `report.format` | report | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P1 | DE-04.1B | supported_with_tenant_settings | high |
| `report.endorsement` | report | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P0 | already_implemented | supported_with_tenant_settings | high |
| `report.user.access_right` | security | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P1 | already_implemented | supported_with_tenant_settings | medium |
| `report.web_url` | report | `powerbi.admin_reports` | direct_api_metadata | not_implemented | P1 | DE-04.1E | supported_with_tenant_settings | high |
| `report_page.name` | report_page | `fabric.report_definition` | definition_metadata | acquired_if_returned | P1 | already_implemented | supported_with_resource_permissions | medium |
| `report_page.display_name` | report_page | `fabric.report_definition` | definition_metadata | acquired_if_returned | P1 | already_implemented | supported_with_resource_permissions | medium |
| `report_page.order` | report_page | `fabric.report_definition` | definition_metadata | acquired_if_returned | P1 | already_implemented | supported_with_resource_permissions | medium |
| `report_page.hidden` | report_page | `fabric.report_definition` | definition_metadata | acquired_if_returned | P1 | already_implemented | supported_with_resource_permissions | medium |
| `report_page.width` | report_page | `fabric.report_definition` | definition_metadata | acquired_if_returned | P1 | already_implemented | supported_with_resource_permissions | medium |
| `report_page.height` | report_page | `fabric.report_definition` | definition_metadata | acquired_if_returned | P1 | already_implemented | supported_with_resource_permissions | medium |
| `report_page.filters` | report_page | `fabric.report_definition` | definition_metadata | acquired_if_returned | P1 | already_implemented | supported_with_resource_permissions | medium |
| `report_visual.name` | report_visual | `fabric.report_definition` | definition_metadata | acquired_if_returned | P1 | already_implemented | supported_with_resource_permissions | high |
| `report_visual.visual_type` | report_visual | `fabric.report_definition` | definition_metadata | acquired_if_returned | P1 | already_implemented | supported_with_resource_permissions | high |
| `report_visual.position` | report_visual | `fabric.report_definition` | definition_metadata | acquired_if_returned | P1 | already_implemented | supported_with_resource_permissions | high |
| `report_visual.field_bindings` | report_visual | `fabric.report_definition` | parsed_metadata | acquired_if_returned | P1 | already_implemented | supported_with_resource_permissions | high |
| `report_visual.filters` | report_visual | `fabric.report_definition` | definition_metadata | acquired_if_returned | P1 | already_implemented | supported_with_resource_permissions | high |
| `report_visual.sort` | report_visual | `fabric.report_definition` | definition_metadata | acquired_if_returned | P1 | already_implemented | supported_with_resource_permissions | high |
| `report_visual.conditional_formatting` | report_visual | `proposed.fabric.report_definition` | parsed_metadata | not_implemented | P2 | DE-04.1C | supported_with_resource_permissions | low |
| `semantic_model.id` | semantic_model | `powerbi.workspace_scanner` | direct_api_metadata | acquired | P0 | already_implemented | supported_with_tenant_settings | high |
| `semantic_model.name` | semantic_model | `powerbi.workspace_scanner` | direct_api_metadata | acquired | P0 | already_implemented | supported_with_tenant_settings | high |
| `semantic_model.configured_by` | semantic_model | `powerbi.workspace_scanner` | direct_api_metadata | acquired | P0 | already_implemented | supported_with_tenant_settings | high |
| `semantic_model.target_storage_mode` | semantic_model | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P1 | DE-04.1B | supported_with_tenant_settings | high |
| `semantic_model.schema_retrieval_error` | semantic_model | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P0 | already_implemented | supported_with_tenant_settings | high |
| `semantic_model.refresh.is_refreshable` | semantic_model | `powerbi.admin_datasets` | direct_api_metadata | not_implemented | P1 | DE-04.1E | supported_with_tenant_settings | high |
| `table.name` | table | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P0 | already_implemented | supported_with_tenant_settings | high |
| `table.is_hidden` | table | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P0 | already_implemented | supported_with_tenant_settings | high |
| `table.source_expression` | power_query | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P0 | already_implemented | supported_with_tenant_settings | high |
| `column.name` | column | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P0 | already_implemented | supported_with_tenant_settings | high |
| `column.data_type` | column | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P0 | already_implemented | supported_with_tenant_settings | high |
| `column.is_hidden` | column | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P0 | already_implemented | supported_with_tenant_settings | high |
| `column.expression` | column | `fabric.semantic_model_definition` | definition_metadata | acquired_if_returned | P1 | already_implemented | supported_with_resource_permissions | high |
| `measure.name` | measure | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P0 | already_implemented | supported_with_tenant_settings | high |
| `measure.expression` | measure | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P0 | already_implemented | supported_with_tenant_settings | high |
| `measure.description` | measure | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P0 | already_implemented | supported_with_tenant_settings | high |
| `measure.display_folder` | measure | `fabric.semantic_model_definition` | definition_metadata | acquired_if_returned | P2 | already_implemented | supported_with_resource_permissions | high |
| `measure.dynamic_format_string` | measure | `fabric.semantic_model_definition` | definition_metadata | acquired_if_returned | P2 | already_implemented | supported_with_resource_permissions | medium |
| `relationship.definition` | relationship | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P1 | DE-04.1B | supported_with_tenant_settings | low |
| `relationship.from_column` | relationship | `fabric.semantic_model_definition` | definition_metadata | acquired_if_returned | P1 | already_implemented | supported_with_resource_permissions | high |
| `calculation_group.name` | calculation_group | `fabric.semantic_model_definition` | definition_metadata | acquired_if_returned | P1 | already_implemented | supported_with_resource_permissions | high |
| `calculation_item.expression` | calculation_group | `fabric.semantic_model_definition` | definition_metadata | acquired_if_returned | P1 | already_implemented | supported_with_resource_permissions | high |
| `hierarchy.name` | model_object | `fabric.semantic_model_definition` | definition_metadata | acquired_if_returned | P2 | already_implemented | supported_with_resource_permissions | high |
| `perspective.name` | model_object | `proposed.fabric.semantic_model_definition` | definition_metadata | not_implemented | P2 | DE-04.1D | supported_with_resource_permissions | high |
| `named_expression.expression` | power_query | `fabric.semantic_model_definition` | definition_metadata | acquired_if_returned | P1 | already_implemented | supported_with_resource_permissions | high |
| `role.filter_expression` | security | `fabric.semantic_model_definition` | definition_metadata | acquired_if_returned | P1 | already_implemented | supported_with_resource_permissions | high |
| `semantic_model.shared_expression` | power_query | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P0 | already_implemented | supported_with_tenant_settings | high |
| `semantic_model.role.name` | security | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P0 | already_implemented | supported_with_tenant_settings | high |
| `data_source.connection_details` | data_source | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P0 | already_implemented | supported_with_tenant_settings | medium |
| `dependency.upstream_dataflow` | dependency | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P0 | already_implemented | supported_with_tenant_settings | medium |
| `dependency.upstream_dataset` | dependency | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P1 | already_implemented | supported_with_tenant_settings | high |
| `fabric_artifact.item.id` | fabric_artifact | `fabric.items` | direct_api_metadata | acquired | P0 | already_implemented | supported_with_resource_permissions | high |
| `fabric_artifact.notebook.definition` | fabric_artifact | `proposed.fabric.item_definition` | definition_metadata | not_implemented | P3 | deferred | supported_with_resource_permissions | high |
| `usage.activity.operation` | usage_operational | `powerbi.activity_events` | direct_api_metadata | acquired | P0 | already_implemented | supported_with_tenant_settings | high |
| `usage.field.consumed` | usage_operational | `unresolved` | observed_operational_evidence | not_applicable | excluded | excluded | unsupported | medium |
| `dependency.dax.parsed` | dependency | `derived.dax_parser` | derived_dependency | not_implemented | P2 | deferred | unresolved | medium |
| `xmla.calculation_dependency` | dependency | `proposed.xmla.semantic_model_metadata` | direct_api_metadata | not_implemented | P2 | deferred | supported_with_capacity_or_licensing | high |
| `tenant.capacity.sku` | tenant_platform | `powerbi.capacities` | direct_api_metadata | acquired | P0 | already_implemented | supported_with_tenant_settings | high |
| `workspace.is_on_dedicated_capacity` | workspace | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P1 | DE-04.1B | supported_with_tenant_settings | high |
| `workspace.tags` | workspace | `fabric.admin_workspaces` | direct_api_metadata | acquired_if_returned | P0 | already_implemented | supported | high |
| `report.report_type` | report | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P1 | DE-04.1B | supported_with_tenant_settings | high |
| `report.sensitivity_label` | security | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P1 | DE-04.1B | supported_with_tenant_settings | high |
| `report.created_by` | report | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P1 | DE-04.1B | supported_with_tenant_settings | high |
| `report.definition.parts` | report | `fabric.report_definition` | definition_metadata | acquired_if_returned | P1 | already_implemented | supported_with_resource_permissions | high |
| `report.bookmark.definition` | report | `proposed.fabric.report_definition` | definition_metadata | not_implemented | P2 | DE-04.1C | supported_with_resource_permissions | high |
| `semantic_model.description` | semantic_model | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P1 | DE-04.1B | supported_with_tenant_settings | high |
| `semantic_model.schema_may_not_be_up_to_date` | semantic_model | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P0 | already_implemented | supported_with_tenant_settings | high |
| `semantic_model.definition.parts` | semantic_model | `fabric.semantic_model_definition` | definition_metadata | acquired_if_returned | P1 | already_implemented | supported_with_resource_permissions | high |
| `table.description` | table | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P0 | already_implemented | supported_with_tenant_settings | high |
| `table.partition.mode` | table | `fabric.semantic_model_definition` | definition_metadata | acquired_if_returned | P1 | already_implemented | supported_with_resource_permissions | high |
| `column.format_string` | column | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P0 | already_implemented | supported_with_tenant_settings | high |
| `column.source_column` | column | `fabric.semantic_model_definition` | definition_metadata | acquired_if_returned | P2 | already_implemented | supported_with_resource_permissions | high |
| `measure.format_string` | measure | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P0 | already_implemented | supported_with_tenant_settings | high |
| `measure.is_hidden` | measure | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P0 | already_implemented | supported_with_tenant_settings | high |
| `relationship.cardinality` | relationship | `fabric.semantic_model_definition` | definition_metadata | acquired_if_returned | P1 | already_implemented | supported_with_resource_permissions | high |
| `data_source.gateway_id` | data_source | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P1 | already_implemented | supported_with_tenant_settings | high |
| `dataflow.id` | fabric_artifact | `powerbi.workspace_scanner` | direct_api_metadata | acquired_if_returned | P1 | DE-04.1B | supported_with_tenant_settings | high |
| `fabric_artifact.lakehouse.inventory` | fabric_artifact | `fabric.items` | direct_api_metadata | acquired | P1 | already_implemented | supported_with_resource_permissions | high |
| `workspace.git.connection` | workspace | `unresolved` | direct_api_metadata | not_implemented | P3 | deferred | unresolved | unresolved |
| `usage.refresh.history` | usage_operational | `powerbi.refresh_history` | direct_api_metadata | acquired | P0 | already_implemented | supported_with_tenant_settings | high |
| `directory.user.id` | security | `graph.users` | direct_api_metadata | acquired | P0 | already_implemented | supported | high |

## How to read current coverage

- `acquired`: current executable acquisition requests or returns the attribute in the implemented path.
- `acquired_if_returned`: Bronze would preserve the attribute if the live or simulated payload includes it, but current demonstration payloads often omit it.
- `not_requested`: the implemented scanner source does not currently request the optional flag required for the attribute.
- `not_implemented`: the acquisition interface is proposed or cataloged but not executed.
- `not_applicable`: the attribute is unsupported or derived and is not an acquisition target in this phase.
