# Silver data contracts

Status: proposed DE-06A design. These contracts are independent of Parquet, DuckDB, and CSV implementations.

Naming conventions: snake_case, explicit identifier suffixes, UTC timestamps, boolean names that state the condition, and no ambiguous names such as `date`, `status`, `value`, `type`, or `id` when a more specific name is required.

Unknown values remain null. Companion availability or resolution fields are used where null alone is insufficient.

Machine-readable schemas: `config/contracts/silver/column-schemas.json`.

## `tenant`

- Domain: inventory
- Grain: one row per tenant
- Primary key: `tenant_id`
- Historical behavior: identity
- Sensitivity: operational
- Phase: DE-06B

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `tenant_id` | string | utf8 | false | Tenant identifier. | operational |
| `tenant_display_name` | string | utf8 | true | Tenant display name when known. | operational |

## `capacity`

- Domain: inventory
- Grain: one row per capacity
- Primary key: `capacity_key`
- Historical behavior: identity
- Sensitivity: operational
- Phase: DE-06B

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `capacity_key` | string | utf8 | false | Deterministic capacity key. | operational |
| `tenant_id` | string | utf8 | false | Tenant identifier. | operational |
| `capacity_id` | string | utf8 | false | Source capacity identifier. | operational |

## `capacity_observation`

- Domain: inventory
- Grain: one capacity observation
- Primary key: `capacity_observation_id`
- Historical behavior: append_observation
- Sensitivity: operational
- Phase: DE-06B

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `capacity_observation_id` | string | utf8 | false | Observation row key. | operational |
| `capacity_key` | string | utf8 | false | Capacity key. | operational |
| `capacity_name` | string | utf8 | true | Observed capacity name. | operational |
| `sku_name` | string | utf8 | true | Observed SKU. | operational |
| `capacity_state` | string | utf8 | true | Observed capacity state. | operational |
| `region_name` | string | utf8 | true | Observed region. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `workspace`

- Domain: inventory
- Grain: one row per workspace
- Primary key: `workspace_key`
- Historical behavior: identity
- Sensitivity: operational
- Phase: DE-06B

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `workspace_key` | string | utf8 | false | Deterministic workspace key. | operational |
| `tenant_id` | string | utf8 | false | Tenant identifier. | operational |
| `workspace_id` | string | utf8 | false | Source workspace identifier. | operational |

## `workspace_observation`

- Domain: inventory
- Grain: one workspace observation
- Primary key: `workspace_observation_id`
- Historical behavior: append_observation
- Sensitivity: operational
- Phase: DE-06B

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `workspace_observation_id` | string | utf8 | false | Observation row key. | operational |
| `workspace_key` | string | utf8 | false | Workspace key. | operational |
| `workspace_name` | string | utf8 | true | Observed workspace name. | operational |
| `workspace_type` | string | utf8 | true | Observed workspace type. | operational |
| `workspace_state` | string | utf8 | true | Observed workspace state. | operational |
| `capacity_id` | string | utf8 | true | Observed capacity assignment. | operational |
| `workspace_description` | string | utf8 | true | Observed description. | operational |
| `domain_id` | string | utf8 | true | Observed domain identifier. | operational |
| `is_on_dedicated_capacity` | boolean | bool | true | Dedicated capacity flag when returned. | operational |
| `workspace_tags` | string | utf8 | true | Observed tags. | operational |
| `source_id` | string | utf8 | false | Contributing source. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `artifact`

- Domain: inventory
- Grain: one row per artifact
- Primary key: `artifact_key`
- Historical behavior: identity
- Sensitivity: operational
- Phase: DE-06B

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `artifact_key` | string | utf8 | false | Deterministic artifact key. | operational |
| `tenant_id` | string | utf8 | false | Tenant identifier. | operational |
| `artifact_id` | string | utf8 | false | Source artifact identifier. | operational |
| `artifact_type` | string | utf8 | false | Artifact type. | operational |

## `artifact_observation`

- Domain: inventory
- Grain: one artifact observation
- Primary key: `artifact_observation_id`
- Historical behavior: append_observation
- Sensitivity: operational
- Phase: DE-06B

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `artifact_observation_id` | string | utf8 | false | Observation row key. | operational |
| `artifact_key` | string | utf8 | false | Artifact key. | operational |
| `workspace_key` | string | utf8 | true | Containing workspace key. | operational |
| `artifact_name` | string | utf8 | true | Observed artifact name. | operational |
| `source_id` | string | utf8 | false | Contributing source. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `directory_principal`

- Domain: identity
- Grain: one row per principal
- Primary key: `principal_key`
- Historical behavior: identity
- Sensitivity: confidential
- Phase: DE-06B

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `principal_key` | string | utf8 | false | Deterministic principal key. | operational |
| `tenant_id` | string | utf8 | false | Tenant identifier. | operational |
| `principal_id` | string | utf8 | false | Directory object identifier. | operational |
| `principal_type` | string | utf8 | false | User, group, or service principal. | operational |

## `directory_principal_observation`

- Domain: identity
- Grain: one principal observation
- Primary key: `principal_observation_id`
- Historical behavior: append_observation
- Sensitivity: confidential
- Phase: DE-06B

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `principal_observation_id` | string | utf8 | false | Observation row key. | operational |
| `principal_key` | string | utf8 | false | Principal key. | operational |
| `display_name` | string | utf8 | true | Observed display name. | confidential |
| `user_principal_name` | string | utf8 | true | Observed UPN. | confidential |
| `account_enabled` | boolean | bool | true | Directory account enabled flag. | operational |
| `user_type` | string | utf8 | true | Observed user type. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `group_membership_observation`

- Domain: identity
- Grain: one membership observation
- Primary key: `membership_observation_id`
- Historical behavior: append_observation
- Sensitivity: confidential
- Phase: DE-06B

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `membership_observation_id` | string | utf8 | false | Observation row key. | operational |
| `group_principal_key` | string | utf8 | false | Group key. | operational |
| `member_principal_key` | string | utf8 | true | Member key when resolved. | operational |
| `member_principal_id` | string | utf8 | true | Unresolved member identifier. | operational |
| `membership_kind` | string | utf8 | false | direct or transitive. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `employment_status_observation`

- Domain: identity
- Grain: one employment observation
- Primary key: `employment_observation_id`
- Historical behavior: effective_dated
- Sensitivity: confidential
- Phase: DE-06E

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `employment_observation_id` | string | utf8 | false | Observation row key. | operational |
| `principal_key` | string | utf8 | true | Principal key when resolved. | operational |
| `employment_status` | string | utf8 | true | Employment status. | operational |
| `source_availability` | string | utf8 | false | Whether the source was acquired. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `unresolved_principal`

- Domain: identity
- Grain: one unresolved principal reference
- Primary key: `unresolved_principal_id`
- Historical behavior: append_observation
- Sensitivity: confidential
- Phase: DE-06B

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `unresolved_principal_id` | string | utf8 | false | Unresolved reference key. | operational |
| `principal_reference` | string | utf8 | false | Source principal reference. | operational |
| `resolution_status` | string | utf8 | false | unresolved or ambiguous. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `workspace_role_assignment`

- Domain: access
- Grain: one workspace role observation
- Primary key: `role_assignment_id`
- Historical behavior: append_observation
- Sensitivity: confidential
- Phase: DE-06B

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `role_assignment_id` | string | utf8 | false | Assignment observation key. | operational |
| `workspace_key` | string | utf8 | false | Workspace key. | operational |
| `principal_key` | string | utf8 | true | Principal key when resolved. | operational |
| `principal_id` | string | utf8 | true | Source principal identifier. | operational |
| `principal_type` | string | utf8 | true | Principal type. | operational |
| `workspace_role` | string | utf8 | true | Observed workspace role. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `artifact_permission_assignment`

- Domain: access
- Grain: one artifact permission observation
- Primary key: `permission_assignment_id`
- Historical behavior: append_observation
- Sensitivity: confidential
- Phase: DE-06B

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `permission_assignment_id` | string | utf8 | false | Permission observation key. | operational |
| `artifact_key` | string | utf8 | false | Artifact key. | operational |
| `principal_id` | string | utf8 | true | Source principal identifier. | operational |
| `access_right` | string | utf8 | true | Observed access right. | operational |
| `evidence_source` | string | utf8 | false | Scanner, supplementary, or other source. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `ownership_assignment`

- Domain: access
- Grain: one ownership observation
- Primary key: `ownership_assignment_id`
- Historical behavior: effective_dated
- Sensitivity: confidential
- Phase: DE-06E

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `ownership_assignment_id` | string | utf8 | false | Ownership observation key. | operational |
| `artifact_id` | string | utf8 | true | Owned artifact identifier. | operational |
| `owner_principal_id` | string | utf8 | true | Owner identifier. | operational |
| `ownership_role` | string | utf8 | true | Ownership role. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `approved_external_admin`

- Domain: access
- Grain: one approved admin record
- Primary key: `approved_admin_id`
- Historical behavior: effective_dated
- Sensitivity: confidential
- Phase: DE-06E

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `approved_admin_id` | string | utf8 | false | Approved admin key. | operational |
| `principal_id` | string | utf8 | true | Approved principal identifier. | operational |

## `governance_exception`

- Domain: governance
- Grain: one exception record
- Primary key: `exception_id`
- Historical behavior: effective_dated
- Sensitivity: confidential
- Phase: DE-06E

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `exception_id` | string | utf8 | false | Exception identifier. | operational |
| `exception_scope` | string | utf8 | true | Exception scope. | operational |
| `exception_reason` | string | utf8 | true | Exception reason. | operational |

## `report`

- Domain: report_structure
- Grain: one row per report
- Primary key: `report_key`
- Historical behavior: identity
- Sensitivity: operational
- Phase: DE-06B

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `report_key` | string | utf8 | false | Deterministic report key. | operational |
| `artifact_key` | string | utf8 | false | Artifact key. | operational |
| `tenant_id` | string | utf8 | false | Tenant identifier. | operational |
| `report_id` | string | utf8 | false | Source report identifier. | operational |

## `report_observation`

- Domain: report_structure
- Grain: one report observation
- Primary key: `report_observation_id`
- Historical behavior: append_observation
- Sensitivity: operational
- Phase: DE-06B

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `report_observation_id` | string | utf8 | false | Observation row key. | operational |
| `report_key` | string | utf8 | false | Report key. | operational |
| `workspace_key` | string | utf8 | true | Report workspace key. | operational |
| `report_name` | string | utf8 | true | Observed report name. | operational |
| `dataset_id` | string | utf8 | true | Observed bound model identifier. | operational |
| `dataset_workspace_id` | string | utf8 | true | Observed model workspace identifier. | operational |
| `report_format` | string | utf8 | true | Observed report format. | operational |
| `report_type` | string | utf8 | true | Observed report type. | operational |
| `endorsement` | string | utf8 | true | Observed endorsement. | operational |
| `created_by` | string | utf8 | true | Observed creator. | operational |
| `created_at` | timestamp_utc | timestamp[us, UTC] | true | Source-reported creation time. | operational |
| `modified_by` | string | utf8 | true | Observed modifier. | operational |
| `sensitivity_label` | string | utf8 | true | Observed sensitivity label. | confidential |
| `web_url` | string | utf8 | true | Report URL when acquired. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `report_definition_observation`

- Domain: report_structure
- Grain: one definition observation
- Primary key: `report_definition_observation_id`
- Historical behavior: append_observation
- Sensitivity: confidential
- Phase: DE-06C

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `report_definition_observation_id` | string | utf8 | false | Definition observation key. | operational |
| `report_key` | string | utf8 | false | Report key. | operational |
| `definition_format` | string | utf8 | true | PBIR or PBIR-Legacy. | operational |
| `definition_fingerprint` | string | utf8 | true | Definition content fingerprint. | operational |
| `parser_status` | string | utf8 | false | Parser outcome. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `report_page`

- Domain: report_structure
- Grain: one row per report page
- Primary key: `page_key`
- Historical behavior: identity
- Sensitivity: confidential
- Phase: DE-06C

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `page_key` | string | utf8 | false | Parent-scoped page key. | operational |
| `report_key` | string | utf8 | false | Report key. | operational |
| `page_name` | string | utf8 | false | Definition page name. | operational |

## `report_page_observation`

- Domain: report_structure
- Grain: one page observation
- Primary key: `page_observation_id`
- Historical behavior: append_observation
- Sensitivity: confidential
- Phase: DE-06C

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `page_observation_id` | string | utf8 | false | Page observation key. | operational |
| `page_key` | string | utf8 | false | Page key. | operational |
| `page_display_name` | string | utf8 | true | Observed display name. | operational |
| `page_order` | integer | int32 | true | Observed page order. | operational |
| `visibility_state` | string | utf8 | true | Observed visibility. | operational |
| `page_width` | integer | int32 | true | Observed width. | operational |
| `page_height` | integer | int32 | true | Observed height. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `report_visual`

- Domain: report_structure
- Grain: one row per visual
- Primary key: `visual_key`
- Historical behavior: identity
- Sensitivity: confidential
- Phase: DE-06C

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `visual_key` | string | utf8 | false | Parent-scoped visual key. | operational |
| `page_key` | string | utf8 | false | Page key. | operational |
| `visual_name` | string | utf8 | false | Definition visual name. | operational |

## `report_visual_observation`

- Domain: report_structure
- Grain: one visual observation
- Primary key: `visual_observation_id`
- Historical behavior: append_observation
- Sensitivity: confidential
- Phase: DE-06C

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `visual_observation_id` | string | utf8 | false | Visual observation key. | operational |
| `visual_key` | string | utf8 | false | Visual key. | operational |
| `visual_type` | string | utf8 | true | Observed visual type. | operational |
| `position_x` | float | float64 | true | Observed x position. | operational |
| `position_y` | float | float64 | true | Observed y position. | operational |
| `visual_width` | float | float64 | true | Observed width. | operational |
| `visual_height` | float | float64 | true | Observed height. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `report_visual_field_reference`

- Domain: report_structure
- Grain: one visual field reference observation
- Primary key: `field_reference_id`
- Historical behavior: append_observation
- Sensitivity: confidential
- Phase: DE-06C

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `field_reference_id` | string | utf8 | false | Field reference key. | operational |
| `visual_key` | string | utf8 | false | Visual key. | operational |
| `query_ref` | string | utf8 | true | Source query reference. | operational |
| `referenced_entity_name` | string | utf8 | true | Referenced table or entity name. | operational |
| `referenced_property_name` | string | utf8 | true | Referenced measure or column name. | operational |
| `reference_kind` | string | utf8 | true | Measure, column, or other. | operational |
| `resolution_status` | string | utf8 | false | resolved, unresolved, or ambiguous. | operational |
| `resolved_object_key` | string | utf8 | true | Resolved model object key. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `report_filter`

- Domain: report_structure
- Grain: one filter observation
- Primary key: `filter_id`
- Historical behavior: append_observation
- Sensitivity: confidential
- Phase: DE-06C

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `filter_id` | string | utf8 | false | Filter observation key. | operational |
| `owner_object_key` | string | utf8 | false | Owning report, page, or visual key. | operational |
| `filter_name` | string | utf8 | true | Filter name. | operational |
| `filter_scope` | string | utf8 | false | report, page, or visual. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `report_sort`

- Domain: report_structure
- Grain: one sort observation
- Primary key: `sort_id`
- Historical behavior: append_observation
- Sensitivity: confidential
- Phase: DE-06C

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `sort_id` | string | utf8 | false | Sort observation key. | operational |
| `visual_key` | string | utf8 | false | Visual key. | operational |
| `sort_direction` | string | utf8 | true | Sort direction. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `report_bookmark`

- Domain: report_structure
- Grain: one bookmark observation
- Primary key: `bookmark_id`
- Historical behavior: append_observation
- Sensitivity: confidential
- Phase: DE-06C

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `bookmark_id` | string | utf8 | false | Bookmark observation key. | operational |
| `report_key` | string | utf8 | false | Report key. | operational |
| `bookmark_name` | string | utf8 | true | Bookmark name when present. | operational |
| `acquisition_status` | string | utf8 | false | Whether bookmark content was independently validated. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `semantic_model`

- Domain: model_structure
- Grain: one row per semantic model
- Primary key: `model_key`
- Historical behavior: identity
- Sensitivity: operational
- Phase: DE-06B

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `model_key` | string | utf8 | false | Deterministic model key. | operational |
| `artifact_key` | string | utf8 | false | Artifact key. | operational |
| `tenant_id` | string | utf8 | false | Tenant identifier. | operational |
| `model_id` | string | utf8 | false | Source model identifier. | operational |

## `semantic_model_observation`

- Domain: model_structure
- Grain: one model observation
- Primary key: `model_observation_id`
- Historical behavior: append_observation
- Sensitivity: operational
- Phase: DE-06B

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `model_observation_id` | string | utf8 | false | Observation row key. | operational |
| `model_key` | string | utf8 | false | Model key. | operational |
| `workspace_key` | string | utf8 | true | Model workspace key. | operational |
| `model_name` | string | utf8 | true | Observed model name. | operational |
| `model_description` | string | utf8 | true | Observed description. | operational |
| `configured_by` | string | utf8 | true | Observed configured-by value. | operational |
| `target_storage_mode` | string | utf8 | true | Observed storage mode. | operational |
| `schema_retrieval_error` | string | utf8 | true | Scanner schema retrieval error. | operational |
| `schema_may_not_be_up_to_date` | boolean | bool | true | Scanner schema freshness flag. | operational |
| `is_refreshable` | boolean | bool | true | Refreshable flag when acquired. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `semantic_model_definition_observation`

- Domain: model_structure
- Grain: one definition observation
- Primary key: `model_definition_observation_id`
- Historical behavior: append_observation
- Sensitivity: secret_risk
- Phase: DE-06C

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `model_definition_observation_id` | string | utf8 | false | Definition observation key. | operational |
| `model_key` | string | utf8 | false | Model key. | operational |
| `definition_format` | string | utf8 | true | TMDL or TMSL. | operational |
| `definition_fingerprint` | string | utf8 | true | Definition content fingerprint. | operational |
| `parser_status` | string | utf8 | false | Parser outcome. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `model_table`

- Domain: model_structure
- Grain: one row per model table
- Primary key: `table_key`
- Historical behavior: identity
- Sensitivity: operational
- Phase: DE-06C

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `table_key` | string | utf8 | false | Parent-scoped table key. | operational |
| `model_key` | string | utf8 | false | Model key. | operational |
| `table_name` | string | utf8 | false | Table name. | operational |

## `model_table_observation`

- Domain: model_structure
- Grain: one table observation
- Primary key: `table_observation_id`
- Historical behavior: append_observation
- Sensitivity: operational
- Phase: DE-06C

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `table_observation_id` | string | utf8 | false | Table observation key. | operational |
| `table_key` | string | utf8 | false | Table key. | operational |
| `table_description` | string | utf8 | true | Observed description. | operational |
| `is_hidden` | boolean | bool | true | Hidden flag. | operational |
| `source_id` | string | utf8 | false | Contributing source. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `model_column`

- Domain: model_structure
- Grain: one row per column
- Primary key: `column_key`
- Historical behavior: identity
- Sensitivity: operational
- Phase: DE-06C

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `column_key` | string | utf8 | false | Parent-scoped column key. | operational |
| `table_key` | string | utf8 | false | Table key. | operational |
| `column_name` | string | utf8 | false | Column name. | operational |

## `model_column_observation`

- Domain: model_structure
- Grain: one column observation
- Primary key: `column_observation_id`
- Historical behavior: append_observation
- Sensitivity: operational
- Phase: DE-06C

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `column_observation_id` | string | utf8 | false | Column observation key. | operational |
| `column_key` | string | utf8 | false | Column key. | operational |
| `data_type` | string | utf8 | true | Observed data type. | operational |
| `is_hidden` | boolean | bool | true | Hidden flag. | operational |
| `format_string` | string | utf8 | true | Format string. | operational |
| `source_column` | string | utf8 | true | Source column name. | operational |
| `is_calculated` | boolean | bool | true | Calculated column flag. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `model_measure`

- Domain: model_structure
- Grain: one row per measure
- Primary key: `measure_key`
- Historical behavior: identity
- Sensitivity: operational
- Phase: DE-06C

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `measure_key` | string | utf8 | false | Parent-scoped measure key. | operational |
| `table_key` | string | utf8 | false | Table key. | operational |
| `measure_name` | string | utf8 | false | Measure name. | operational |

## `model_measure_observation`

- Domain: model_structure
- Grain: one measure observation
- Primary key: `measure_observation_id`
- Historical behavior: append_observation
- Sensitivity: operational
- Phase: DE-06C

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `measure_observation_id` | string | utf8 | false | Measure observation key. | operational |
| `measure_key` | string | utf8 | false | Measure key. | operational |
| `measure_description` | string | utf8 | true | Observed description. | operational |
| `display_folder` | string | utf8 | true | Display folder. | operational |
| `format_string` | string | utf8 | true | Format string. | operational |
| `is_hidden` | boolean | bool | true | Hidden flag. | operational |
| `has_expression` | boolean | bool | false | Whether a restricted expression row exists. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `model_relationship`

- Domain: model_structure
- Grain: one row per model relationship
- Primary key: `model_relationship_key`
- Historical behavior: identity
- Sensitivity: operational
- Phase: DE-06C

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `model_relationship_key` | string | utf8 | false | Relationship key. | operational |
| `model_key` | string | utf8 | false | Model key. | operational |
| `relationship_name` | string | utf8 | true | Relationship name when present. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `model_relationship_observation`

- Domain: model_structure
- Grain: one relationship observation
- Primary key: `model_relationship_observation_id`
- Historical behavior: append_observation
- Sensitivity: operational
- Phase: DE-06C

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `model_relationship_observation_id` | string | utf8 | false | Relationship observation key. | operational |
| `model_relationship_key` | string | utf8 | false | Relationship key. | operational |
| `from_column_key` | string | utf8 | true | From column key. | operational |
| `to_column_key` | string | utf8 | true | To column key. | operational |
| `from_cardinality` | string | utf8 | true | From cardinality. | operational |
| `to_cardinality` | string | utf8 | true | To cardinality. | operational |
| `cross_filter_behavior` | string | utf8 | true | Cross-filter behavior. | operational |
| `is_active` | boolean | bool | true | Active flag. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `model_partition`

- Domain: model_structure
- Grain: one row per partition
- Primary key: `partition_key`
- Historical behavior: identity
- Sensitivity: confidential
- Phase: DE-06C

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `partition_key` | string | utf8 | false | Partition key. | operational |
| `table_key` | string | utf8 | false | Table key. | operational |
| `partition_name` | string | utf8 | false | Partition name. | operational |

## `model_partition_observation`

- Domain: model_structure
- Grain: one partition observation
- Primary key: `partition_observation_id`
- Historical behavior: append_observation
- Sensitivity: confidential
- Phase: DE-06C

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `partition_observation_id` | string | utf8 | false | Partition observation key. | operational |
| `partition_key` | string | utf8 | false | Partition key. | operational |
| `partition_mode` | string | utf8 | true | Partition mode. | operational |
| `has_expression` | boolean | bool | false | Whether a restricted expression row exists. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `model_expression`

- Domain: model_structure
- Grain: one expression observation
- Primary key: `expression_id`
- Historical behavior: append_observation
- Sensitivity: secret_risk
- Phase: DE-06C

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `expression_id` | string | utf8 | false | Expression row key. | operational |
| `owner_object_key` | string | utf8 | false | Owning object key. | operational |
| `expression_kind` | string | utf8 | false | dax, power_query, sql, security, or format. | operational |
| `expression_text` | string | utf8 | true | Restricted expression text. | secret_risk |
| `expression_availability` | string | utf8 | false | present, missing, or unauthorized. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `model_calculation_group`

- Domain: model_structure
- Grain: one row per calculation group
- Primary key: `calculation_group_key`
- Historical behavior: identity
- Sensitivity: operational
- Phase: DE-06C

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `calculation_group_key` | string | utf8 | false | Calculation group key. | operational |
| `model_key` | string | utf8 | false | Model key. | operational |
| `calculation_group_name` | string | utf8 | false | Calculation group name. | operational |

## `model_calculation_item`

- Domain: model_structure
- Grain: one calculation item observation
- Primary key: `calculation_item_id`
- Historical behavior: append_observation
- Sensitivity: confidential
- Phase: DE-06C

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `calculation_item_id` | string | utf8 | false | Calculation item key. | operational |
| `calculation_group_key` | string | utf8 | false | Calculation group key. | operational |
| `calculation_item_name` | string | utf8 | false | Calculation item name. | operational |
| `precedence` | integer | int32 | true | Precedence when present. | operational |
| `has_expression` | boolean | bool | false | Whether a restricted expression row exists. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `model_hierarchy`

- Domain: model_structure
- Grain: one hierarchy observation
- Primary key: `hierarchy_id`
- Historical behavior: append_observation
- Sensitivity: operational
- Phase: DE-06C

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `hierarchy_id` | string | utf8 | false | Hierarchy observation key. | operational |
| `table_key` | string | utf8 | false | Table key. | operational |
| `hierarchy_name` | string | utf8 | false | Hierarchy name. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `model_role`

- Domain: model_structure
- Grain: one role observation
- Primary key: `role_id`
- Historical behavior: append_observation
- Sensitivity: confidential
- Phase: DE-06C

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `role_id` | string | utf8 | false | Role observation key. | operational |
| `model_key` | string | utf8 | false | Model key. | operational |
| `role_name` | string | utf8 | false | Role name. | operational |
| `model_permission` | string | utf8 | true | Model permission. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `model_table_permission`

- Domain: model_structure
- Grain: one table permission observation
- Primary key: `table_permission_id`
- Historical behavior: append_observation
- Sensitivity: confidential
- Phase: DE-06C

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `table_permission_id` | string | utf8 | false | Table permission key. | operational |
| `role_id` | string | utf8 | false | Role key. | operational |
| `table_name` | string | utf8 | false | Table name. | operational |
| `has_filter_expression` | boolean | bool | false | Whether a restricted security expression exists. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `model_column_permission`

- Domain: model_structure
- Grain: one column permission observation
- Primary key: `column_permission_id`
- Historical behavior: append_observation
- Sensitivity: confidential
- Phase: DE-06C

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `column_permission_id` | string | utf8 | false | Column permission key. | operational |
| `role_id` | string | utf8 | false | Role key. | operational |
| `table_name` | string | utf8 | true | Table name. | operational |
| `column_name` | string | utf8 | true | Column name. | operational |
| `metadata_permission` | string | utf8 | true | Metadata permission. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `model_data_source`

- Domain: model_structure
- Grain: one data source observation
- Primary key: `data_source_id`
- Historical behavior: append_observation
- Sensitivity: secret_risk
- Phase: DE-06C

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `data_source_id` | string | utf8 | false | Data source observation key. | operational |
| `model_key` | string | utf8 | false | Model key. | operational |
| `gateway_id` | string | utf8 | true | Gateway identifier when returned. | operational |
| `connection_details` | string | utf8 | true | Restricted connection details. | secret_risk |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `workspace_capacity_assignment`

- Domain: relationships
- Grain: one assignment observation
- Primary key: `assignment_id`
- Historical behavior: append_observation
- Sensitivity: operational
- Phase: DE-06D

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `assignment_id` | string | utf8 | false | Assignment observation key. | operational |
| `workspace_key` | string | utf8 | false | Workspace key. | operational |
| `capacity_id` | string | utf8 | true | Assigned capacity identifier. | operational |
| `resolution_status` | string | utf8 | false | resolved or unresolved. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `report_model_binding`

- Domain: relationships
- Grain: one binding observation
- Primary key: `binding_id`
- Historical behavior: append_observation
- Sensitivity: operational
- Phase: DE-06D

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `binding_id` | string | utf8 | false | Binding observation key. | operational |
| `report_key` | string | utf8 | false | Report key. | operational |
| `report_workspace_id` | string | utf8 | true | Report workspace identifier. | operational |
| `model_id` | string | utf8 | true | Bound model identifier. | operational |
| `model_workspace_id` | string | utf8 | true | Model workspace identifier. | operational |
| `binding_evidence_type` | string | utf8 | false | scanner, definition, or both. | operational |
| `resolution_status` | string | utf8 | false | resolved, unresolved, or conflicting. | operational |
| `is_cross_workspace` | boolean | bool | true | Whether report and model workspaces differ. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `relationship_edge`

- Domain: relationships
- Grain: one relationship observation
- Primary key: `relationship_edge_id`
- Historical behavior: append_observation
- Sensitivity: operational
- Phase: DE-06D

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `relationship_edge_id` | string | utf8 | false | Relationship edge key. | operational |
| `source_object_key` | string | utf8 | false | Source object key. | operational |
| `target_object_key` | string | utf8 | true | Resolved target object key. | operational |
| `target_reference` | string | utf8 | true | Unresolved target reference. | operational |
| `relationship_type` | string | utf8 | false | Relationship type. | operational |
| `evidence_type` | string | utf8 | false | direct, definition, resolved, derived, parsed, inferred, or unresolved. | operational |
| `resolution_status` | string | utf8 | false | Resolution status. | operational |
| `derivation_method` | string | utf8 | true | Derivation method when derived. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `unresolved_reference`

- Domain: relationships
- Grain: one unresolved reference
- Primary key: `unresolved_reference_id`
- Historical behavior: append_observation
- Sensitivity: operational
- Phase: DE-06D

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `unresolved_reference_id` | string | utf8 | false | Unresolved reference key. | operational |
| `source_object_key` | string | utf8 | false | Source object key. | operational |
| `target_reference` | string | utf8 | false | Unresolved target reference. | operational |
| `reference_kind` | string | utf8 | false | Reference kind. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `expression_dependency`

- Domain: relationships
- Grain: one dependency observation
- Primary key: `dependency_id`
- Historical behavior: append_observation
- Sensitivity: confidential
- Phase: DE-06D

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `dependency_id` | string | utf8 | false | Dependency key. | operational |
| `owner_object_key` | string | utf8 | false | Owning object key. | operational |
| `target_reference` | string | utf8 | true | Target reference. | operational |
| `dependency_kind` | string | utf8 | false | explicit, parsed, dynamic, or unresolved. | operational |
| `parser_status` | string | utf8 | false | Parser outcome. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `activity_event`

- Domain: activity
- Grain: one activity event
- Primary key: `activity_event_id`
- Historical behavior: immutable_event
- Sensitivity: confidential
- Phase: DE-06E

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `activity_event_id` | string | utf8 | false | Activity event key. | operational |
| `tenant_id` | string | utf8 | false | Tenant identifier. | operational |
| `source_event_id` | string | utf8 | false | Source event identifier. | operational |
| `operation_name` | string | utf8 | true | Operation identifier. | operational |
| `event_at` | timestamp_utc | timestamp[us, UTC] | true | Source event time. | operational |
| `actor_principal_id` | string | utf8 | true | Actor identifier. | confidential |
| `workspace_id` | string | utf8 | true | Workspace identifier. | operational |
| `report_id` | string | utf8 | true | Report identifier. | operational |
| `model_id` | string | utf8 | true | Model identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `activity_classification`

- Domain: activity
- Grain: one classification per event and taxonomy version
- Primary key: `classification_id`
- Historical behavior: versioned_derived
- Sensitivity: operational
- Phase: DE-06E

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `classification_id` | string | utf8 | false | Classification key. | operational |
| `activity_event_id` | string | utf8 | false | Activity event key. | operational |
| `taxonomy_version` | string | utf8 | false | Taxonomy version. | operational |
| `activity_category` | string | utf8 | false | Activity category. | operational |
| `classification_status` | string | utf8 | false | classified or unclassified. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `activity_attribution`

- Domain: activity
- Grain: one attribution per event and target
- Primary key: `attribution_id`
- Historical behavior: versioned_derived
- Sensitivity: operational
- Phase: DE-06E

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `attribution_id` | string | utf8 | false | Attribution key. | operational |
| `activity_event_id` | string | utf8 | false | Activity event key. | operational |
| `target_artifact_id` | string | utf8 | true | Attributed artifact identifier. | operational |
| `attribution_kind` | string | utf8 | false | direct, indirect, unresolved, or unsupported. | operational |
| `binding_observation_id` | string | utf8 | true | Historical binding used for indirect attribution. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `activity_coverage_period`

- Domain: activity
- Grain: one coverage day
- Primary key: `coverage_period_id`
- Historical behavior: periodic_observation
- Sensitivity: operational
- Phase: DE-06E

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `coverage_period_id` | string | utf8 | false | Coverage period key. | operational |
| `tenant_id` | string | utf8 | false | Tenant identifier. | operational |
| `activity_date` | date | date32 | false | Coverage date. | operational |
| `coverage_status` | string | utf8 | false | covered, missing, or recovered. | operational |
| `available_at` | timestamp_utc | timestamp[us, UTC] | true | When coverage became available. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `activity_taxonomy`

- Domain: activity
- Grain: one operation classification rule
- Primary key: `taxonomy_rule_id`
- Historical behavior: versioned_reference
- Sensitivity: operational
- Phase: DE-06E

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `taxonomy_rule_id` | string | utf8 | false | Taxonomy rule key. | operational |
| `taxonomy_version` | string | utf8 | false | Taxonomy version. | operational |
| `operation_name` | string | utf8 | false | Operation identifier. | operational |
| `activity_category` | string | utf8 | false | Activity category. | operational |
| `item_attribution` | string | utf8 | false | Attribution rule. | operational |

## `refresh_event`

- Domain: operations
- Grain: one refresh event
- Primary key: `refresh_event_id`
- Historical behavior: immutable_event
- Sensitivity: operational
- Phase: DE-06E

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `refresh_event_id` | string | utf8 | false | Refresh event key. | operational |
| `model_id` | string | utf8 | true | Model identifier. | operational |
| `request_id` | string | utf8 | true | Refresh request identifier. | operational |
| `refresh_status` | string | utf8 | true | Refresh status. | operational |
| `refresh_type` | string | utf8 | true | Refresh type. | operational |
| `started_at` | timestamp_utc | timestamp[us, UTC] | true | Refresh start time. | operational |
| `ended_at` | timestamp_utc | timestamp[us, UTC] | true | Refresh end time. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `refreshable_observation`

- Domain: operations
- Grain: one refreshable observation
- Primary key: `refreshable_observation_id`
- Historical behavior: append_observation
- Sensitivity: operational
- Phase: DE-06E

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `refreshable_observation_id` | string | utf8 | false | Refreshable observation key. | operational |
| `model_id` | string | utf8 | true | Model identifier. | operational |
| `refresh_kind` | string | utf8 | true | Refreshable kind. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `gateway`

- Domain: operations
- Grain: one row per gateway
- Primary key: `gateway_key`
- Historical behavior: identity
- Sensitivity: operational
- Phase: DE-06E

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `gateway_key` | string | utf8 | false | Gateway key. | operational |
| `tenant_id` | string | utf8 | false | Tenant identifier. | operational |
| `gateway_id` | string | utf8 | false | Gateway identifier. | operational |

## `gateway_observation`

- Domain: operations
- Grain: one gateway observation
- Primary key: `gateway_observation_id`
- Historical behavior: append_observation
- Sensitivity: operational
- Phase: DE-06E

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `gateway_observation_id` | string | utf8 | false | Gateway observation key. | operational |
| `gateway_key` | string | utf8 | false | Gateway key. | operational |
| `gateway_name` | string | utf8 | true | Gateway name. | operational |
| `gateway_status` | string | utf8 | true | Gateway status. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `gateway_availability_interval`

- Domain: operations
- Grain: one availability interval
- Primary key: `gateway_interval_id`
- Historical behavior: periodic_observation
- Sensitivity: operational
- Phase: DE-06E

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `gateway_interval_id` | string | utf8 | false | Interval key. | operational |
| `gateway_id` | string | utf8 | true | Gateway identifier. | operational |
| `interval_start_at` | timestamp_utc | timestamp[us, UTC] | true | Interval start. | operational |
| `availability_state` | string | utf8 | true | Availability state. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `gateway_architecture_assignment`

- Domain: operations
- Grain: one architecture assignment
- Primary key: `architecture_assignment_id`
- Historical behavior: effective_dated
- Sensitivity: operational
- Phase: DE-06E

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `architecture_assignment_id` | string | utf8 | false | Assignment key. | operational |
| `model_id` | string | utf8 | true | Model identifier. | operational |
| `architecture_class` | string | utf8 | true | Architecture class. | operational |

## `capacity_utilization_observation`

- Domain: capacity
- Grain: one capacity hour or telemetry observation
- Primary key: `capacity_utilization_id`
- Historical behavior: periodic_observation
- Sensitivity: operational
- Phase: DE-06E

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `capacity_utilization_id` | string | utf8 | false | Utilization observation key. | operational |
| `capacity_id` | string | utf8 | true | Capacity identifier. | operational |
| `interval_start_at` | timestamp_utc | timestamp[us, UTC] | true | Interval start. | operational |
| `eligible_operations` | integer | int64 | true | Eligible operations. | operational |
| `delayed_operations` | integer | int64 | true | Delayed operations. | operational |
| `rejected_operations` | integer | int64 | true | Rejected operations. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `license_sku`

- Domain: licensing
- Grain: one SKU observation
- Primary key: `sku_observation_id`
- Historical behavior: append_observation
- Sensitivity: operational
- Phase: DE-06E

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `sku_observation_id` | string | utf8 | false | SKU observation key. | operational |
| `sku_id` | string | utf8 | true | SKU identifier. | operational |
| `sku_part_number` | string | utf8 | true | SKU part number. | operational |

## `user_license_assignment`

- Domain: licensing
- Grain: one user-SKU assignment observation
- Primary key: `license_assignment_id`
- Historical behavior: append_observation
- Sensitivity: confidential
- Phase: DE-06E

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `license_assignment_id` | string | utf8 | false | License assignment key. | operational |
| `principal_id` | string | utf8 | true | User identifier. | operational |
| `sku_id` | string | utf8 | true | SKU identifier. | operational |
| `sku_part_number` | string | utf8 | true | SKU part number. | operational |
| `assignment_state` | string | utf8 | true | Assignment state when returned. | operational |
| `assignment_source` | string | utf8 | true | Direct or group-based when known. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `license_expenditure`

- Domain: licensing
- Grain: one expenditure observation
- Primary key: `license_expenditure_id`
- Historical behavior: periodic_observation
- Sensitivity: confidential
- Phase: DE-06E

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `license_expenditure_id` | string | utf8 | false | Expenditure key. | operational |
| `period_start` | date | date32 | true | Period start. | operational |
| `sku_part_number` | string | utf8 | true | SKU part number. | operational |
| `amount` | decimal | decimal128(18, 2) | true | Expenditure amount. | operational |
| `currency_code` | string | utf8 | true | Currency code. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `capacity_expenditure`

- Domain: capacity
- Grain: one expenditure observation
- Primary key: `capacity_expenditure_id`
- Historical behavior: periodic_observation
- Sensitivity: confidential
- Phase: DE-06E

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `capacity_expenditure_id` | string | utf8 | false | Expenditure key. | operational |
| `period_start` | date | date32 | true | Period start. | operational |
| `capacity_id` | string | utf8 | true | Capacity identifier. | operational |
| `amount` | decimal | decimal128(18, 2) | true | Expenditure amount. | operational |
| `currency_code` | string | utf8 | true | Currency code. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `workload_requirement`

- Domain: licensing
- Grain: one workload requirement
- Primary key: `workload_requirement_id`
- Historical behavior: effective_dated
- Sensitivity: operational
- Phase: DE-06E

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `workload_requirement_id` | string | utf8 | false | Requirement key. | operational |
| `workload_id` | string | utf8 | true | Workload identifier. | operational |
| `required_sku` | string | utf8 | true | Required SKU. | operational |

## `governance_policy`

- Domain: governance
- Grain: one policy version
- Primary key: `policy_id`
- Historical behavior: versioned_reference
- Sensitivity: operational
- Phase: DE-06E

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `policy_id` | string | utf8 | false | Policy key. | operational |
| `policy_version` | string | utf8 | true | Policy version. | operational |
| `policy_document` | string | utf8 | true | Policy document text. | operational |

## `content_lifecycle_observation`

- Domain: governance
- Grain: one lifecycle observation
- Primary key: `lifecycle_observation_id`
- Historical behavior: append_observation
- Sensitivity: operational
- Phase: DE-06E

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `lifecycle_observation_id` | string | utf8 | false | Lifecycle observation key. | operational |
| `artifact_id` | string | utf8 | true | Artifact identifier. | operational |
| `lifecycle_state` | string | utf8 | true | Lifecycle state. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `freshness_requirement`

- Domain: governance
- Grain: one freshness requirement
- Primary key: `freshness_requirement_id`
- Historical behavior: effective_dated
- Sensitivity: operational
- Phase: DE-06E

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `freshness_requirement_id` | string | utf8 | false | Requirement key. | operational |
| `model_id` | string | utf8 | true | Model identifier. | operational |
| `required_freshness_hours` | integer | int32 | true | Required freshness in hours. | operational |

## `incident`

- Domain: governance
- Grain: one incident
- Primary key: `incident_id`
- Historical behavior: immutable_event
- Sensitivity: operational
- Phase: DE-06E

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `incident_id` | string | utf8 | false | Incident identifier. | operational |
| `severity` | integer | int32 | true | Incident severity. | operational |
| `category` | string | utf8 | true | Incident category. | operational |
| `opened_at` | timestamp_utc | timestamp[us, UTC] | true | Opened time. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `adoption_target`

- Domain: governance
- Grain: one adoption target
- Primary key: `adoption_target_id`
- Historical behavior: effective_dated
- Sensitivity: operational
- Phase: DE-06E

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `adoption_target_id` | string | utf8 | false | Target key. | operational |
| `target_scope` | string | utf8 | true | Target scope. | operational |
| `target_value` | float | float64 | true | Target value. | operational |

## `tenant_setting_observation`

- Domain: inventory
- Grain: one tenant setting observation
- Primary key: `tenant_setting_observation_id`
- Historical behavior: append_observation
- Sensitivity: operational
- Phase: DE-06E

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `tenant_setting_observation_id` | string | utf8 | false | Setting observation key. | operational |
| `setting_name` | string | utf8 | true | Setting name. | operational |
| `setting_value` | string | utf8 | true | Setting value. | operational |
| `source_availability` | string | utf8 | false | Whether the source was acquired. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `evidence_lineage`

- Domain: quality
- Grain: one lineage record
- Primary key: `lineage_id`
- Historical behavior: append_only
- Sensitivity: operational
- Phase: DE-06B

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `lineage_id` | string | utf8 | false | Lineage identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `payload_id` | string | utf8 | true | Bronze payload identifier. | operational |
| `source_id` | string | utf8 | false | Source identifier. | operational |
| `definition_part_path` | string | utf8 | true | Definition part path when applicable. | operational |
| `origin` | string | utf8 | false | Evidence origin. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `parser_outcome`

- Domain: quality
- Grain: one parser outcome
- Primary key: `parser_outcome_id`
- Historical behavior: append_only
- Sensitivity: operational
- Phase: DE-06C

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `parser_outcome_id` | string | utf8 | false | Parser outcome key. | operational |
| `definition_format` | string | utf8 | true | Definition format. | operational |
| `parser_status` | string | utf8 | false | Parser status. | operational |
| `parser_version` | string | utf8 | false | Parser version. | operational |
| `unsupported_constructs` | string | utf8 | true | Unsupported constructs. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `source_conflict`

- Domain: quality
- Grain: one conflict record
- Primary key: `conflict_id`
- Historical behavior: append_only
- Sensitivity: operational
- Phase: DE-06D

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `conflict_id` | string | utf8 | false | Conflict key. | operational |
| `entity_key` | string | utf8 | false | Entity key. | operational |
| `attribute_name` | string | utf8 | false | Attribute name. | operational |
| `selected_value` | string | utf8 | true | Selected canonical value when authority applies. | operational |
| `conflict_status` | string | utf8 | false | unresolved or selected. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `completeness_record`

- Domain: quality
- Grain: one completeness record
- Primary key: `completeness_id`
- Historical behavior: append_only
- Sensitivity: operational
- Phase: DE-06B

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `completeness_id` | string | utf8 | false | Completeness key. | operational |
| `scope_kind` | string | utf8 | false | source, resource, entity, attribute, or period. | operational |
| `scope_key` | string | utf8 | false | Scope key. | operational |
| `completeness_status` | string | utf8 | false | Completeness status. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `data_quality_issue`

- Domain: quality
- Grain: one issue
- Primary key: `issue_id`
- Historical behavior: append_only
- Sensitivity: operational
- Phase: DE-06F

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `issue_id` | string | utf8 | false | Issue identifier. | operational |
| `table_name` | string | utf8 | false | Table name. | operational |
| `rule_name` | string | utf8 | false | Rule name. | operational |
| `severity` | string | utf8 | false | Severity. | operational |
| `observed_condition` | string | utf8 | false | Observed condition. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `transformation_run`

- Domain: quality
- Grain: one transformation run
- Primary key: `transformation_run_id`
- Historical behavior: append_only
- Sensitivity: operational
- Phase: DE-06B

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `transformation_run_id` | string | utf8 | false | Transformation run identifier. | operational |
| `schema_version` | string | utf8 | false | Silver schema version. | operational |
| `started_at` | timestamp_utc | timestamp[us, UTC] | false | Run start. | operational |
| `completed_at` | timestamp_utc | timestamp[us, UTC] | true | Run completion. | operational |
| `run_status` | string | utf8 | false | Run status. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |

## `quarantine_record`

- Domain: quality
- Grain: one quarantined record
- Primary key: `quarantine_id`
- Historical behavior: append_only
- Sensitivity: confidential
- Phase: DE-06E

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `quarantine_id` | string | utf8 | false | Quarantine key. | operational |
| `source_id` | string | utf8 | false | Source identifier. | operational |
| `record_key` | string | utf8 | true | Source record key. | operational |
| `quarantine_reason` | string | utf8 | false | Quarantine reason. | operational |
| `tenant_id` | string | utf8 | false | Fictional or enterprise tenant identifier. | operational |
| `source_observation_id` | string | utf8 | false | Bronze observation identifier. | operational |
| `evidence_availability_at` | timestamp_utc | timestamp[us, UTC] | false | When the evidence became available. | operational |
| `acquired_at` | timestamp_utc | timestamp[us, UTC] | true | Acquisition completion time when recorded. | operational |
| `completeness_status` | string | utf8 | false | Observation completeness. | operational |
| `lineage_id` | string | utf8 | false | Evidence lineage identifier. | operational |
| `transformation_run_id` | string | utf8 | false | Silver transformation run identifier. | operational |

## `legacy_silver_compat_map`

- Domain: quality
- Grain: one compatibility mapping
- Primary key: `compat_map_id`
- Historical behavior: versioned_reference
- Sensitivity: operational
- Phase: DE-06F

| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |
| --- | --- | --- | --- | --- | --- |
| `compat_map_id` | string | utf8 | false | Compatibility map key. | operational |
| `legacy_table` | string | utf8 | false | Current Silver table. | operational |
| `proposed_table` | string | utf8 | false | Proposed Silver table. | operational |
| `mapping_status` | string | utf8 | false | planned or validated. | operational |
