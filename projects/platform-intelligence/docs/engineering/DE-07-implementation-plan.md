# DE-07 implementation plan

DE-07A designed the Gold architecture. DE-07A.1 completed the targeted Silver compatibility corrections required before production Gold implementation.

DE-07A.1 is accepted because the owner issued DE-07B. DE-07B implemented the shared Gold foundation, Inventory Hygiene, Governance & Security, and candidate results for the seven assigned KPIs. Official assessments remain on legacy Gold.

## Shared prerequisites

1. Owner approval of the proposed Gold architecture. Recorded as D-07A-01.
2. Targeted Silver corrections for dropped supplementary attributes. Completed in DE-07A.1, subject to owner acceptance.
3. Owner decision D-07-LIC-01. Recorded as Options A and C.
4. Owner decision D-07A-ATTR-01. Implemented where `ViewReport` event-level semantics are verified.
5. Shared Gold context tables and as-of dimensions. Not implemented in DE-07A.1.

## Targeted Silver corrections completed

| Table | Restored |
| --- | --- |
| ownership_assignment | owner_kind, owner_status, item_type, effective_from, effective_to |
| content_lifecycle_observation | created_at, deleted_at, effective_from, content_type, workspace_id |
| freshness_requirement | refresh_dependent, duration_threshold_minutes, freshness_class |
| governance_exception | exception_type, approval_status, effective_from, effective_to, policy_id |
| approved_external_admin | workspace_id, effective_from |
| workload_requirement | capacity_placement, license_requirement |
| capacity_expenditure | period_end |
| license_expenditure | period_end |
| activity_attribution | versioned event-level and historical-binding hierarchy |

Catalog remains 89 tables. Production Gold remains on legacy Silver.

## DE-07B — Inventory Hygiene and Governance & Security

Scope: shared context, inventory, inactivity, ownership, access, exceptions, governance classifications, related views, and candidate KPI dispositions.

Status: implemented as parallel Gold v2 migration candidates. DE-07B was conditionally accepted. DE-07B.1 completed targeted validation and contract hardening, subject to owner acceptance. See `DE-07B.1-gold-foundation-validation.md`.

Acceptance: unused, stale, orphaned, and four governance KPIs can be calculated from Gold facts using corrected Silver evidence, without changing official definitions. Candidate results are not replacement official assessments.

The five additional catalog objects implemented during DE-07B remain accepted: `fact_freshness_requirement`, `fact_model_refresh_state`, `vw_stale_models_and_reports`, `fact_assessment_kpi`, `fact_kpi_contribution`, and `fact_evidence_sufficiency` for the seven assigned KPIs. DE-07C remains deferred until DE-07B.1 is accepted.

## DE-07C — Semantic Model & Data Health and Reliability & Operations

Scope: freshness, refresh, reuse, gateway, incidents, capacity hours.

## DE-07D — Usage & Adoption Effectiveness and FinOps & Capacity Management

Scope: adoption, endorsement, concentration, licensing, placement, expenditure, capacity efficiency.

Official licensing KPI remains unchanged.

## DE-07E — Scoring integration and historical assessment reconciliation

Scope: evidence sufficiency, KPI actuals, contributions, scoring interface, eight historical assessments.

Corrected attribution differences from legacy behavior must be reviewed here. Official historical assessments remain unchanged until an approved cutover.

## DE-07F — Independent validation and controlled cutover

Legacy remains the rollback path.

## DE-07P

Portfolio publication after implementation. Not started.

## Remaining limitations

Employment observations, CU-seconds, historical service plans, unverified non-`ViewReport` `DatasetId` semantics, and unsupported acquisition interfaces remain open. They are not Silver transformation defects.
