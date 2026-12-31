# DE-06B — Silver v2 foundation, core inventory, identity, and access

Status: accepted. Owner issuance of DE-06C is the recorded acceptance of DE-06B.

## Scope

DE-06B implements the approved Silver v2 foundation and the catalog tables assigned to this phase:

`tenant`, `capacity`, `capacity_observation`, `workspace`, `workspace_observation`, `artifact`, `artifact_observation`, `directory_principal`, `directory_principal_observation`, `group_membership_observation`, `unresolved_principal`, `workspace_role_assignment`, `artifact_permission_assignment`, `report`, `report_observation`, `semantic_model`, `semantic_model_observation`, `evidence_lineage`, `completeness_record`, `transformation_run`.

`data_quality_issue` was moved from DE-06F to DE-06B so quality records can be produced with the first runtime. Grain and columns are unchanged.

Licensing tables remain DE-06E. `workspace_capacity_assignment` remains DE-06D. Capacity placement is stored on `workspace_observation.capacity_id`. Users, groups, and service principals are `directory_principal.principal_type` values.

## Approved decisions

D-06A-01 through D-06A-10 are recorded as approved. Native definition parsers were not implemented.

## Architecture

Silver v2 lives in `src/platform_intelligence/silver_v2/` and is separate from legacy `silver/build.py`. New processing reads Bronze only through `BronzeEvidenceReader`. Gold is not redirected.

```text
BronzeEvidenceReader
  -> evidence selection and integrity
  -> source extraction
  -> identity and reconciliation
  -> standardized entities and observations
  -> quality and provenance
  -> Parquet
  -> DuckDB and CSV publication
```

Implemented in DE-06B: reader consumption, identity, history, workspace reconciliation, inventory, directory, access, completeness, quality, provenance, Parquet, DuckDB views, incremental state, CLI, and fictional CSV publication.

Future: native definition parsers, structural metadata, restricted expressions, generic lineage, activity, licensing operations, Gold cutover.

## Implemented results

The metadata baseline transform selected 122 observations and 36 payloads. Run identifier: `sv2-b2e1847db3feab7c`.

| Entity | Count |
| --- | --- |
| Tenant | 1 (`kinfield-fictional`) |
| Capacity | 1 (`Kinfield Shared`, F64, Active, East US) |
| Workspaces | 3 |
| Reports | 13 |
| Semantic models | 9 |
| Artifacts | 25 |
| Directory principals | 7 |
| Membership observations | 8 |
| Workspace role assignments | 16 |
| Artifact permission assignments | 57 |
| Unresolved principals | 1 |

Actual CSV samples are under `sample-data/silver/`.

## Walkthrough

- Tenant `kinfield-fictional`
- Capacity `6d0e541e-6b60-8ca6-2409-f11dc553b7b3`
- Workspace `3152c861-3637-3245-b441-7dcc35ff534e` named Kinfield Workspace 1
- Report `8c3a31a8-d63c-6c55-53f0-0cc6a5c14030` named Operational Performance in Workspace 2, with `dataset_id` `a16f2a97-234f-0c76-a330-baca31659b4d` and `dataset_workspace_id` `3152c861-3637-3245-b441-7dcc35ff534e`
- Semantic model `a16f2a97-234f-0c76-a330-baca31659b4d` named Model 1
- User `038842ac-7c48-4806-bf99-2708636921b9` named Kinfield User 1
- Direct membership of that user in Kinfield Analysts
- Workspace 1 Admin assignment for that user
- Model 1 `ReadWrite` permission for that user from `powerbi.admin_datasets`
- Completeness remains source-scoped, including unauthorized `fabric.items` observations
- Workspace 1 Fabric observation `obs-b26cd710d0f0ebd73fd138b033ede38b` traces to payload `7e5cf15585e7f9e05b5a213d82eab9e1f7d1b24a10516f03584f094c0c7648ff`

## Limitations

- Report pages, visuals, model objects, and expressions are not parsed.
- Cross-workspace binding resolution remains DE-06D.
- The metadata baseline uses one evaluation timestamp. DE-06B.1 added isolated `kinfield-silver-validation-1` fixtures for rename, late arrival, unauthorized membership, and complete-empty membership.
- `supplementary.item_permissions` in this baseline references placeholder identifiers that do not match inventory artifacts.
- Local Parquet and DuckDB are not enterprise access control.

## Completion recommendation

The shared foundation and approved DE-06B tables are implemented. Owner review is required before DE-06C.
