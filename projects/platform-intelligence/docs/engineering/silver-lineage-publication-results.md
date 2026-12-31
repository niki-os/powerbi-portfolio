# Silver lineage publication results

Status: DE-06D.

Publication used actual validated Parquet from `kinfield-metadata-acquisition-1`. Rows were not manually constructed.

| Table | Runtime rows | Published rows | Path | Disposition |
| --- | --- | --- | --- | --- |
| `report_model_binding` | 49 | 49 | `sample-data/silver/relationships/report_model_binding.csv` | published |
| `relationship_edge` | 840 | 840 | `sample-data/silver/relationships/relationship_edge.csv` | published |
| `expression_dependency` | 294 | 294 | `sample-data/silver/relationships/expression_dependency.csv` | published |
| `unresolved_reference` | 8 | 8 | `sample-data/silver/relationships/unresolved_reference.csv` | published |
| `workspace_capacity_assignment` | 9 | 9 | `sample-data/silver/relationships/workspace_capacity_assignment.csv` | published |
| `source_conflict` | 2 | 2 | `sample-data/silver/quality/source_conflict.csv` | published |

Restricted tables remain unpublished: `model_expression`, `model_data_source`, `semantic_model_definition_observation`.

Published bindings join to published `report` identities. Expression dependency rows contain extracted references such as `Sales[Amount]`, not full expression text.

The timing sidecar remains a runtime Silver output and is not a published catalog CSV.

Evidence: `de06d-evidence/publication-validation.json`.
