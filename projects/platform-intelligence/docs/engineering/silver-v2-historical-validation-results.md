# Silver v2 historical validation results

Fixture baseline: `kinfield-silver-validation-1`

Expected results were authored in `validation/expected_silver_validation_1.json` before transformation output was evaluated.

## Timestamps

| Label | Evidence availability | Role |
| --- | --- | --- |
| T1 | 2026-12-10T10:00:00Z | Initial complete snapshot |
| T2 | 2026-12-12T10:00:00Z | Rename, membership add, role change, source conflict |
| T3 | 2026-12-14T10:00:00Z | Capacity reassignment, account disable, deletion state, partial scanner |
| T4 | 2026-12-16T10:00:00Z | Late-arriving evidence; source observation time 2026-12-11T10:00:00Z |
| T5 | 2026-12-17T10:00:00Z | Unauthorized membership |
| T6 | 2026-12-18T10:00:00Z | Complete-empty membership |

## Walkthrough

Workspace `a1111111-1111-4111-8111-111111111111`:

| Availability | Source | Observed name | Capacity | Tags |
| --- | --- | --- | --- | --- |
| T1 | fabric.admin_workspaces | Alpha Workspace | CAP_1 | finance,validation |
| T1 | powerbi.workspace_scanner | Alpha Workspace | CAP_1 | null |
| T2 | fabric.admin_workspaces | Alpha Workspace Renamed | CAP_1 | finance,renamed |
| T2 | powerbi.workspace_scanner | Alpha Workspace Scanner Name | CAP_1 | null |
| T3 | fabric.admin_workspaces | Alpha Workspace Renamed | CAP_2 | finance,renamed |
| T4 | fabric.admin_workspaces | Alpha Workspace Late Observed | CAP_1 | late |

Logical identity remained `tenant|workspace|native_id`. Display name did not establish identity. Workspace `a2222222-2222-4222-8222-222222222222` kept the duplicate name `Alpha Workspace`.

At cutoff T2, late evidence was unavailable. The original T2 selection excluded `Alpha Workspace Late Observed` and remained reproducible on rerun. At cutoff T4, restated selection included the late observation. Original T1 and T2 observations remained present.

Current-state reconciliation at T2 preferred Fabric name `Alpha Workspace Renamed`, recorded `conflicting` status, and preserved the competing Scanner name `Alpha Workspace Scanner Name`. Workspace B Fabric observations omitted capacity, so Scanner capacity `e1111111-1111-4111-8111-111111111111` was used as fallback at T1.

T3 Fabric evidence recorded workspace C state `Deleted`. Partial T3 Scanner inventory contained only workspace A. Workspace B remained present.

Account `f1111111-1111-4111-8111-111111111111` changed from enabled at T1 to disabled at T3.

## Authority

Approved DE-06B authority rules were exercised for workspace name and capacity, artifact and report names, directory account status, workspace roles, and artifact permissions. Competing observations remain in the observation tables. Canonical current views record the selected source observation.

`fabric.report_definition` remains the preferred source for `report.dataset_id` in the approved contract. DE-06B does not parse definitions, so Scanner `datasetId` remains the available DE-06B source.

## Limitations

Observed change is recorded at evidence availability unless the source establishes an effective time. The late-arriving fixture preserves an earlier source observation time and does not treat that time as an effective date.
