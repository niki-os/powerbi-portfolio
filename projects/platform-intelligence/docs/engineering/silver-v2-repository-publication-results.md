# Silver v2 repository publication results

Publication destination: `sample-data/silver/`

Evidence baseline: `kinfield-metadata-acquisition-1`  
Schema version: `silver-schema-0`  
Transformation version: `silver-v2-de06b1-1`  
Run identifier: `sv2-5166b4630a78c294`

The CSV files were generated from validated Parquet output. They are not manually constructed rows. Existing Bronze samples were not modified.

## Published tables

21 implemented tables were published. Every implemented DE-06B table has a CSV sample, schema reference, and table-index row.

| Table | Runtime rows | Published rows | Sensitivity |
| --- | --- | --- | --- |
| tenant | 1 | 1 | operational |
| capacity | 1 | 1 | operational |
| capacity_observation | 1 | 1 | operational |
| workspace | 3 | 3 | operational |
| workspace_observation | 9 | 9 | operational |
| artifact | 25 | 25 | operational |
| artifact_observation | 81 | 81 | operational |
| directory_principal | 7 | 7 | confidential |
| directory_principal_observation | 7 | 7 | confidential |
| group_membership_observation | 8 | 8 | confidential |
| unresolved_principal | 1 | 1 | confidential |
| workspace_role_assignment | 16 | 16 | confidential |
| artifact_permission_assignment | 57 | 57 | confidential |
| report | 13 | 13 | operational |
| report_observation | 40 | 40 | operational |
| semantic_model | 9 | 9 | operational |
| semantic_model_observation | 37 | 37 | operational |
| evidence_lineage | 122 | 122 | operational |
| completeness_record | 154 | 154 | operational |
| transformation_run | 1 | 1 | operational |
| data_quality_issue | 2 | 2 | operational |

Users, groups, and service principals are published through `directory_principal`. Capacity placement is published through `workspace_observation.capacity_id`.

## Relational consistency

Published keys support:

- capacity to workspace placement
- workspace to artifact inventory
- principal to group membership
- principal to workspace role assignment
- artifact to artifact permission
- observation to evidence lineage

Example L executed those joins against the published CSV files.

## Safety

Publication accepts only the approved fictional metadata baseline and approved fictional origins. Enterprise-origin, unknown-origin, unapproved-baseline, and secret-bearing values are rejected. Confidential identity and access tables are published only because the evidence is fictional. Physical directory separation is not enterprise access control.

## Integrity

`sample-manifest.json` records the source runtime manifest, including Parquet SHA-256 hashes and row counts. CSV publication size for this baseline is 309,929 bytes.
