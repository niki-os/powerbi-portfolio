# Silver v2 independent validation matrix

Independent validation inspected Bronze payloads through `BronzeEvidenceReader`, computed identity keys from the documented `tenant|type|native_id` material, and compared Silver Parquet output. Production extraction, identity, reconciliation, and transformation functions were not reused to generate expected values.

Baselines:

- `kinfield-metadata-acquisition-1`
- `kinfield-silver-validation-1`
- `kinfield-silver-structural-validation-1`

Machine-readable results: `de06b1-evidence/independent-validation.json`, `de06c-evidence/independent-validation.json`, and `de06d-evidence/independent-validation.json`.

| Table | Grain | Identity | Metadata rows | Validation rows | Independent checks | Outcome |
| --- | --- | --- | --- | --- | --- | --- |
| tenant | one tenant | tenant_id | 1 | 1 | primary key, required fields | Passed |
| capacity | one capacity | tenant + capacity native id | 1 | 2 | key semantics, Bronze capacity ids | Passed |
| capacity_observation | one capacity observation | observation key | 1 | 5 | uniqueness, capacity foreign key, sku | Passed |
| workspace | one workspace | tenant + workspace native id | 3 | 3 | key semantics, Bronze workspace ids, duplicate names | Passed |
| workspace_observation | one workspace observation | observation key | 9 | 17 | uniqueness, workspace foreign key, name/capacity/tags | Passed |
| artifact | one artifact | tenant + artifact type + native id | 25 | 7 | key semantics, lakehouse and dataflow ids | Passed |
| artifact_observation | one artifact observation | observation key | 81 | 21 | uniqueness, artifact and workspace foreign keys | Passed |
| directory_principal | one principal | tenant + directory object id | 7 | 9 | key semantics, Graph user ids | Passed |
| directory_principal_observation | one principal observation | observation key | 7 | 12 | uniqueness, principal foreign key | Passed |
| group_membership_observation | one membership observation | observation key | 8 | 5 | uniqueness, direct versus transitive | Passed |
| unresolved_principal | one unresolved reference | observation + reference | 1 | 2 | unresolved identifier preserved | Passed |
| workspace_role_assignment | one role observation | observation key | 16 | 14 | role values, unresolved principals retained | Passed |
| artifact_permission_assignment | one permission observation | observation key | 57 | 8 | access rights, placeholder artifact retained | Passed |
| report | one report | tenant + report native id | 13 | 2 | key semantics, Bronze report ids | Passed |
| report_observation | one report observation | observation key | 40 | 8 | name, dataset, format, endorsement | Passed |
| semantic_model | one model | tenant + model native id | 9 | 2 | key semantics, Bronze model ids | Passed |
| semantic_model_observation | one model observation | observation key | 37 | 8 | name, configured_by, storage mode | Passed |
| evidence_lineage | one lineage record | lineage key | 122 | 31 | Bronze observation coverage | Passed |
| completeness_record | one completeness record | completeness key | 154 | 49 | complete, missing, unauthorized, partial, complete_empty | Passed |
| transformation_run | one run | run id | 1 | 1 | required run fields | Passed |
| data_quality_issue | one issue | issue key | 2 | 3 | unresolved principal and placeholder artifact causes | Passed |

Metadata `completeness_record` increased from 148 to 154 because relationship completeness now retains scoped statuses and missing membership is recorded.

Placeholder artifact `22222222-2222-2222-2222-222222222222` is legitimate fictional supplementary evidence. It remains type `Unknown` because inventory sources did not return that identifier. It is not an internally generated native identifier.

## DE-06C structural tables

Independent DE-06C validation decoded native definition parts without production parsers and compared Silver output. All 29 assigned tables passed. Metadata-baseline row counts:

| Table | Metadata rows | Publication |
| --- | --- | --- |
| model_calculation_group | 7 | published |
| model_calculation_item | 35 | published |
| model_column | 112 | published |
| model_column_observation | 193 | published |
| model_column_permission | 16 | published |
| model_data_source | 74 | restricted_not_published |
| model_expression | 248 | restricted_not_published |
| model_hierarchy | 7 | published |
| model_measure | 42 | published |
| model_measure_observation | 87 | published |
| model_partition | 43 | published |
| model_partition_observation | 59 | published |
| model_relationship | 21 | published |
| model_relationship_observation | 39 | published |
| model_role | 24 | published |
| model_table | 42 | published |
| model_table_observation | 72 | published |
| model_table_permission | 40 | published |
| parser_outcome | 44 | published |
| report_bookmark | 0 | schema_only |
| report_definition_observation | 15 | published |
| report_filter | 96 | published |
| report_page | 41 | published |
| report_page_observation | 41 | published |
| report_sort | 48 | published |
| report_visual | 49 | published |
| report_visual_field_reference | 80 | published |
| report_visual_observation | 49 | published |
| semantic_model_definition_observation | 29 | restricted_not_published |

## DE-06D relationship tables

Independent DE-06D validation derived expected bindings, field resolutions, and DAX references without production resolvers. All 6 assigned tables passed. Metadata-baseline row counts:

| Table | Metadata rows | Publication |
| --- | --- | --- |
| report_model_binding | 49 | published |
| relationship_edge | 840 | published |
| expression_dependency | 294 | published |
| unresolved_reference | 8 | published |
| source_conflict | 2 | published |
| workspace_capacity_assignment | 9 | published |
