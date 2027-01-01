# DE-07B Gold inventory, governance, and shared foundation

Contract status: implemented as parallel Gold v2 migration candidates. Official assessments remain on legacy Gold.

## Owner approvals recorded

Owner issuance of DE-07B records acceptance of DE-07A.1 and approval of:

1. Closure of targeted Silver compatibility corrections.
2. DE-07B implementation, including the shared Gold foundation.
3. Preservation of corrected attribution semantics and independent reconciliation of legitimate analytical differences.
4. Preservation of the authoritative historical baseline until controlled cutover.
5. Strengthening DE-11 to explicitly include Databricks-compatible enterprise deployment and portability.

The seven previously approved DE-07A decisions remain in force.

## Architecture assignment

Approved catalog: 41 physical tables and 15 consumption views.

DE-07B implemented:

- Shared context and as-of dimensions assigned to DE-07B.
- Inventory Hygiene and Governance & Security facts and views assigned to DE-07B.
- Freshness requirement and model refresh state, plus `vw_stale_models_and_reports`, because DE-07B requires KPI 2 and the stale-content diagnostic. The catalog assigned those objects to DE-07C. This is a documented assignment inconsistency, not a silent architecture change.
- Candidate `fact_assessment_kpi`, `fact_kpi_contribution`, and `fact_evidence_sufficiency` rows for the seven DE-07B KPIs only. The catalog assigned those tables to DE-07E. DE-07B produces candidate dispositions and does not implement scoring.

Empty placeholder tables for later phases were not created.

## Execution path

Gold v2 lives in `src/platform_intelligence/gold_v2/`. Production Gold v2 reads Silver v2 only. Legacy Gold remains authoritative and isolated.

Runtime used for this phase: `runtime/de07b-gold-v2`. Silver input: `runtime/de07a1-replay-silver`.

Versions:

- Gold schema: `gold-schema-0`
- Gold transformation: `gold-v2-de07b-1`
- Analytical contract: `gold-analytical-de07b-1`
- Business rules: `kinfield-gold-rules-de07b-1`
- Silver transformation: `silver-v2-de07a1-1`
- Attribution: `silver-attribution-de07a1-1`
- Taxonomy: `kinfield-activity-ops-1`

## Implementation inventory

| Object | Grain | Silver inputs | Publication |
| --- | --- | --- | --- |
| gold_assessment_context | Assessment identity | analytics assessment runs | Published |
| gold_date | Calendar date | assessment window | Published |
| gold_transformation_run | Gold execution | transformation metadata | Published |
| gold_business_rule_version | Rule set | policy and unused definition | Published |
| dim_workspace_as_of | Workspace and assessment | workspace_observation | Published |
| dim_content_as_of | Report and assessment | report_observation | Published |
| dim_semantic_model_as_of | Model and assessment | semantic_model_observation | Published |
| dim_principal_as_of | Principal and assessment | directory_principal_observation | Published |
| dim_capacity_as_of | Capacity and assessment | capacity_observation | Published |
| dim_gateway_as_of | Gateway and assessment | gateway_observation | Published |
| fact_content_lifecycle | Content item and assessment | content_lifecycle_observation | Published |
| fact_content_inactivity | Content item and assessment | lifecycle, attribution, coverage | Published |
| fact_activity_attribution | Attribution and assessment | activity_attribution, activity_event | Sampled |
| fact_ownership_state | Ownership row and assessment | ownership_assignment | Published |
| fact_freshness_requirement | Model requirement and assessment | freshness_requirement | Published |
| fact_model_refresh_state | Model and assessment | refresh_event, freshness_requirement | Published |
| fact_workspace_access_state | Access assignment and assessment | workspace_role_assignment | Published |
| fact_item_permission_state | Item permission and assessment | artifact_permission_assignment | Published |
| fact_governance_exception | Exception and assessment | governance_exception | Published |
| fact_approved_external_admin | Admin approval and assessment | approved_external_admin, access | Published |
| fact_workspace_governance_classification | Workspace and assessment | access, tags, exceptions | Published |
| fact_evidence_sufficiency | KPI result and assessment | KPI evidence measurements | Published |
| fact_assessment_kpi | KPI and assessment | domain facts | Published |
| fact_kpi_contribution | KPI, entity, and assessment | domain facts | Sampled |
| vw_content_inactivity_distribution | Bucket and assessment | inactivity facts | Published |
| vw_unused_content_investigation | Content item and assessment | inactivity facts | Published |
| vw_orphaned_content | Content item and assessment | ownership facts | Published |
| vw_workspace_access | Access assignment and assessment | access facts | Published |
| vw_governance_exceptions | Exception and assessment | exception facts | Published |
| vw_stale_models_and_reports | Model-report diagnostic | refresh state and bindings | Published |

## Contract notes

- Unused content uses the approved 90-day age and complete 90-day coverage contract.
- Stale content uses per-model `required_freshness_hours`. The prompt wording of 36 hours and eight days is not the approved Kinfield contract.
- Individual access uses policy `max_direct_users=8`. The prompt wording of more than five users is not the approved Kinfield contract.
- Personal sharing evaluates workspace-level and artifact-level non-owner access. Artifact permissions remain usable when the report is absent from the as-of scanner inventory.
- Missing ownership is unknown, not orphaned. Approved service and group owners remain valid.
- Missing permissions are not classified as unshared.
- Approved external-admin registry presence is treated as approval under the existing contract because historical `approval_status` was not supplied.

## Out of scope

DE-07C Model Health and Reliability domains beyond the shared freshness dependency required for KPI 2, Adoption, FinOps, scoring, official cutover, Power BI changes, and Databricks deployment were not started.
