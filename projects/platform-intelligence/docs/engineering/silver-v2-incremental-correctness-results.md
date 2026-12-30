# Silver v2 incremental correctness results

Evidence: `de06b1-evidence/incremental-correctness.json`

## Sequence

1. Transform T1 evidence with a full rebuild.
2. Add a repeated unchanged capacity payload with a distinct observation and run incremental transformation.
3. Add T2 changed evidence and run incremental transformation.
4. Add T3 and T4 evidence, including late arrival, and run incremental transformation.
5. Add T5 unauthorized evidence and run incremental transformation.
6. Add T6 complete-empty evidence and run incremental transformation.
7. Perform a clean full rebuild over the identical final evidence selection.
8. Compare implemented tables.

## Comparison

Compared tables: tenant, capacity, capacity_observation, workspace, workspace_observation, artifact, artifact_observation, directory_principal, directory_principal_observation, group_membership_observation, unresolved_principal, workspace_role_assignment, artifact_permission_assignment, report, report_observation, semantic_model, semantic_model_observation, evidence_lineage, completeness_record, data_quality_issue.

Excluded execution-specific fields: `transformation_run_id`, `lineage_id`, and the `transformation_run` table. Those values include run identity derived from transformation mode.

Material differences: none.

The dedicated repeated unchanged capacity step increased capacity observations from 2 to 4 and did not erase earlier observation history. The final clean rebuild used the T6 fixture selection after that dedicated step.

Transformation version `silver-v2-de06b1-1` and authority version `silver-authority-2` prevent reuse of DE-06B state.

## Recovery

Controlled faults were injected before persistence, during staging, before promotion, before state advancement, and with an invalid staged manifest. Corrupted Bronze evidence failed closed.

Incomplete runs were not marked successful. Previous valid output remained identifiable. Reruns recovered to the independently compared clean rebuild.

This local staging and promotion path is not a distributed transaction guarantee.

## Timings from the correctness sequence

| Step | Seconds |
| --- | --- |
| Initial full | 0.822 |
| Incremental repeated unchanged | 0.739 |
| Incremental changed | 0.928 |
| Incremental late | 0.815 |
| Incremental unauthorized | 0.807 |
| Incremental final | 0.633 |
| Unchanged incremental reuse | 0.331 |
| Clean full rebuild | 0.796 |

Performance improvement is not a DE-06B.1 acceptance requirement. New-evidence incremental processing currently rebuilds the selected observation set.
