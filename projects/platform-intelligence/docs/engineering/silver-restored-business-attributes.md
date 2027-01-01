# Restored Silver business attributes

DE-07A.1 restored business attributes that remained in Bronze after Silver v2 standardization. No new Silver table was required. Existing observation structures were extended.

Transformation version: `silver-v2-de07a1-1`.

## Ownership assignment

Grain: one ownership observation.

Restored: `item_type`, `owner_kind`, `owner_status`, `effective_from`, `effective_to`, `approval_status`, `source_authority`.

Historical runtime rows: 78. Status counts: 72 active, 3 departed, 2 disabled, 1 absent. Two artifacts have multiple owners. Two records have `effective_to`.

Ownership is not collapsed to the latest owner. Employment is not inferred from directory enablement. Ownership is not inferred from workspace administration or content history.

## Content lifecycle observation

Grain: one lifecycle observation.

Restored: `artifact_type`, `workspace_id`, `created_at`, `deleted_at`, `effective_from`, `effective_to`, `source_observed_at`, `source_classification`, `source_authority`.

Historical runtime rows: 76. All 76 have `created_at`. Three have `deleted_at`.

First observation time is not substituted for creation time. Incomplete snapshot absence is not treated as deletion.

## Freshness requirement

Grain: one freshness requirement observation.

Restored: `refresh_dependent`, `freshness_class`, `duration_threshold_minutes`, `duration_threshold_unit`, `effective_from`, `effective_to`, `exception_reference`, `source_authority`.

Historical runtime rows: 28. Refresh-dependent: 27 true, 1 false. Historical source did not supply effective dates; those columns remain null.

Silver does not classify stale content or long-running refreshes.

## Governance exception

Grain: one exception record.

Restored: `exception_type`, `policy_id`, `workspace_id`, `principal_id`, `artifact_id`, `approval_status`, `approval_reference`, `effective_from`, `effective_to`, `source_observed_at`, `source_authority`.

Historical runtime rows: 9. Types: `direct_user_limit` 4, `structural_compliance` 2, `personal_sharing` 1, `single_report_model` 1, `workload_placement` 1.

Exceptions remain typed and scoped. They are not universal exemptions.

## Approved external administrator

Grain: one approval record.

Restored: `workspace_id`, `role_scope`, `effective_from`, `effective_to`, `approval_status`, `source_authority`.

Historical runtime rows: 1. The historical source supplied principal and workspace scope from 2026-04-01. Approval status and role scope were not supplied and remain null.

An approval for one workspace does not authorize the principal in another workspace.

## Workload requirement

Grain: one workload requirement observation.

Restored: `workspace_id`, `license_requirement`, `capacity_placement`, `effective_from`, `effective_to`, `source_authority`. `required_sku` remains a compatibility alias of `license_requirement`.

Historical runtime rows: 23. Placement: 21 dedicated, 1 shared only, 1 shared or dedicated. Historical source did not supply effective dates.

Placement is not inferred from current capacity assignment.

## Commercial expenditure

Capacity expenditure rows: 35. License expenditure rows: 9. `period_end` is preserved. Period end is not inferred from period start. Overlapping records remain distinct because identity includes period end and amount.

December capacity expenditure includes a partial period ending 2026-12-15.

## Additional restorations

- Item permissions retain effective dates, workspace scope, and observation kind. Historical rows: 8.
- Adoption targets retain monthly period start and end.
- Governance policy remains a versioned policy document containing the approved thresholds.

## Temporal integration

Restored effective-dated attributes remain on the business observation and are accompanied by `observation_temporal_evidence`. Unavailable timestamps were not fabricated. The timing sidecar remains a compatibility copy only.

## What Silver does not calculate

Silver does not calculate unused-content, stale-content, orphaned-content, compliance, licensing alignment, cost, or inactivity classifications. Those remain Gold responsibilities.
