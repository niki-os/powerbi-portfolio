# Existing Silver architecture audit

Status: DE-06A audit of the current Silver implementation. No Silver components were removed or replaced.

## Inventory

The current Silver builder is `src/platform_intelligence/silver/build.py`. It writes 30 Parquet tables plus `documents.json` and `silver-summary.json`.

| Existing table | Current grain | Source dependency | Disposition |
| --- | --- | --- | --- |
| `workspace_snapshot` | workspace snapshot row | scanner / Fabric workspace extracts | Replace with `workspace` + `workspace_observation` |
| `report_snapshot` | report snapshot row | scanner | Replace with `report` + `report_observation` |
| `model_snapshot` | model snapshot row | scanner | Replace with `semantic_model` + `semantic_model_observation` |
| `fabric_workspace_snapshot` | Fabric workspace snapshot | Fabric admin workspaces | Consolidate into `workspace_observation` |
| `fabric_item_snapshot` | Fabric item snapshot | Fabric admin items | Consolidate into `artifact_observation` |
| `capacity_snapshot` | capacity snapshot | capacities | Replace with `capacity` + `capacity_observation` |
| `gateway_snapshot` | gateway snapshot | gateway inventory | Replace with `gateway` + `gateway_observation` |
| `user_snapshot` | user snapshot | Graph users | Replace with `directory_principal` + observation |
| `license_detail` | user license row | license extracts | Replace with `user_license_assignment` |
| `access_assignment` | access assignment | workspace access | Replace with `workspace_role_assignment` |
| `access_extract` | access extract completeness | workspace access | Replace with `completeness_record` |
| `activity_event` | activity event | activity events | Extend into standardized `activity_event` |
| `refresh_attempt` | refresh attempt | refresh history | Replace with `refresh_event` |
| `refresh_extract` | refresh extract completeness | refresh history | Replace with `completeness_record` |
| `ownership` | ownership row | supplementary ownership | Replace with `ownership_assignment` |
| `item_permission` | item permission | item permissions | Replace with `artifact_permission_assignment` |
| `content_lifecycle` | lifecycle row | supplementary lifecycle | Replace with `content_lifecycle_observation` |
| `freshness_requirement` | freshness requirement | supplementary | Retain as reference dataset |
| `gateway_architecture` | architecture class | supplementary | Replace with `gateway_architecture_assignment` |
| `gateway_interval` | availability interval | supplementary | Replace with `gateway_availability_interval` |
| `incident` | incident | supplementary | Extend as immutable event |
| `capacity_hour` | capacity hour | supplementary telemetry | Replace with `capacity_utilization_observation` |
| `license_expenditure` | expenditure row | supplementary | Retain and standardize |
| `capacity_expenditure` | expenditure row | supplementary | Retain and standardize |
| `workload_requirement` | requirement row | supplementary | Retain as reference dataset |
| `governance_exception` | exception row | supplementary | Retain as reference dataset |
| `approved_external_admin` | approved admin | supplementary | Retain as reference dataset |
| `quarantine` | quarantined record | Silver builder | Replace with `quarantine_record` |
| `activity_coverage_day` | coverage day | activity extracts + recovery summary | Replace with `activity_coverage_period` |
| `ingestion_execution` | extract execution | legacy Bronze discovery | Replace with `transformation_run` plus Bronze observation lineage |

## Transformation modules

- `bronze_reader.py`: legacy discovery, payload reads, and request reconstruction from logs.
- `silver/build.py`: monolithic builder that projects inventory, activity, refresh, access, licensing, and supplementary records.
- Gold `consumption.py`: activity classification currently lives outside Silver.

## Source and physical coupling

The current builder depends on:

- Legacy `discover_bronze` directory layout.
- Request URLs reconstructed from logs with regular expressions such as `/groups/{id}`.
- Hardcoded activity coverage from `2026-04-01` through `2026-12-15`.
- Snapshot-style tables that collapse history into dated rows.
- Last-snapshot Gold dimensions.

These couplings must remain until compatibility validation. New Silver processing must consume `BronzeEvidenceReader`.

## Identity, history, and classification

Current identity is mostly source identifiers plus snapshot dates. Display names are stored, but subartifact identities for pages, visuals, tables, columns, and measures are absent. Activity events keep the raw operation. Classification is applied in Gold.

Deduplication exists for activity event identifiers and refresh `(model_id, request_id)` pairs. Refresh deduplication keeps the later observed row.

## Missing operational and structural entities

The current Silver model does not standardize:

- Report pages, visuals, filters, and field references.
- Model tables, columns, measures, relationships, partitions, roles, and expressions.
- Cross-workspace bindings as first-class historical relationships.
- Attribute-level source conflicts.
- Parser outcomes.
- Restricted expression tables.
- Evidence lineage from observation to payload.

## Reusable components

Retain temporarily:

- Activity event identity and recovery-aware coverage semantics.
- Refresh request identity.
- Supplementary reference datasets.
- Quarantine of unusable records.
- Independent analytical validators that consume the current Gold outputs.

## Gold dependencies

Gold KPI and export builders read the 30 current Silver tables directly. The proposed replacement is a parallel Silver v2 dataset plus compatibility views. The legacy pipeline remains until DE-07 validation.

## Evaluation of request reconstruction

Existing logic reconstructs workspace and dataset context from legacy request text. DE-05 versioned observations already store source and resource context. The new architecture must read that context from Bronze observations. Reconstruction remains a compatibility path only.

## Performance characteristics

The current builder loads trusted extracts and writes inferred Parquet schemas. Gold loads Silver tables into memory. No enterprise-scale measurements exist. DE-10 must measure the new Silver volumes separately.
