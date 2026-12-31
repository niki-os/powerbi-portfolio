# Silver v2 legacy compatibility results

Legacy Silver remains the authoritative Gold input. DE-06B through DE-06E did not redirect Gold consumers and did not change KPI definitions or scoring configuration. Licensing compatibility for Workload-to-License Alignment is assessed in `silver-licensing-gold-compatibility.md`.

## What was compared

Silver v2 was transformed from `kinfield-metadata-acquisition-1`. The official analytical baseline remains `kinfield-evidence-4`. Those baselines are isolated. Resource identifiers are not treated as interchangeable across fictional baseline versions.

Overlapping operational concepts:

| Concept | Legacy Silver | Silver v2 | Reconciliation note |
| --- | --- | --- | --- |
| Workspace identity | Last-snapshot inventory tables | `workspace` plus append-only `workspace_observation` | Silver v2 preserves repeated observations |
| Artifact identity | Content dimensions and snapshots | `artifact`, `report`, `semantic_model` | Native identifiers remain distinct from display names |
| Directory identity | Limited user projections | `directory_principal` with type | Users, groups, and service principals share one principal table |
| Access | Workspace users where previously extracted | `workspace_role_assignment` and `artifact_permission_assignment` | Roles and artifact permissions remain separate |
| Completeness | Coverage gaps | `completeness_record` | Unauthorized and pending outcomes remain explicit |

Row counts are not expected to match because the grains differ. Silver v2 keeps one identity row and many observation rows. Legacy Silver often keeps snapshot projections.

## Compatibility boundary

No compatibility view currently feeds Gold. Full cutover remains deferred to DE-07 validation and owner approval. Scenario AD confirmed that the legacy `build-silver` path remains available.
