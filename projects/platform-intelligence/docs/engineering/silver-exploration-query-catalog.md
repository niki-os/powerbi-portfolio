# Silver exploration query catalog

Status: DE-06B, DE-06C, and DE-06D exploration views are implemented. DE-06E and later examples remain unimplemented.

| Example | Required tables | Enabling phase | Limitation |
| --- | --- | --- | --- |
| A. Workspace inventory | `workspace`, `workspace_observation`, `capacity`, `artifact`, `ownership_assignment`, `completeness_record` | DE-06B / DE-06E | Ownership may be incomplete |
| B. Report structure | `report`, `report_page`, `report_visual`, `report_visual_field_reference` | DE-06C | Unresolved field references remain |
| C. Model structure | `semantic_model`, `model_table`, `model_column`, `model_measure`, `model_expression`, `model_relationship`, `model_partition` | DE-06C | Expressions are restricted |
| D. Cross-workspace reuse | `report_model_binding`, `report`, `semantic_model` | DE-06D | Binding completeness depends on acquisition |
| E. Measure impact | `report_visual_field_reference`, `model_measure`, `expression_dependency` | DE-06C / DE-06D | Structural references are not consumption |
| F. Column impact | `model_relationship`, `model_column`, `expression_dependency`, `report_visual_field_reference` | DE-06D | Dependency parsing is partial |
| G. Content discovery | model and measure observations, descriptions, endorsements | DE-06C | Business terminology is limited to acquired evidence |
| H. Access and ownership | roles, permissions, ownership, directory principals | DE-06B / DE-06E | Effective access is incomplete |
| I. Activity classification | `activity_event`, `activity_classification`, `activity_attribution` | DE-06E | Gold still applies KPI windows |
| J. Refresh and gateway | `refresh_event`, gateway tables, completeness | DE-06E | Missing history is not success |
| K. Capacity and licensing | capacity, utilization, license assignments, expenditure | DE-06E | SKU assignment is not cost |
| L. Historical reconstruction | observation tables filtered by `evidence_availability_at` | DE-06B onward | Observed time is not always effective time |
| M. Conflicting evidence | source observations, `source_conflict` | DE-06D | Canonical selection may be unresolved |
| N. Evidence traceability | `evidence_lineage` and Bronze reader | DE-06B | Requires Bronze payload access |
| O. Incomplete evidence | `completeness_record`, parser outcomes | DE-06B / DE-06C | Completeness is multi-level |

DE-06B, DE-06C, and DE-06D examples are executable against Silver v2 DuckDB views. Executed DE-06D queries and results are in `silver-lineage-exploration-guide.md` and `de06d-evidence/sql-results.json`. DE-06E and later examples remain design examples. Current structural views select complete parent definitions by source observation chronology and native format.
