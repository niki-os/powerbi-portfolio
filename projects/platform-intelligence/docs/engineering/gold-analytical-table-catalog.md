# Gold analytical table catalog

Contract status: DE-07B implemented the shared foundation, Inventory Hygiene, Governance & Security, candidate KPI outputs for the seven assigned KPIs, and the assigned consumption views. Remaining tables are not implemented.

Physical tables: 41. Consumption views: 15. Table count is not an optimization target.

Machine-readable catalog, columns, and relationships: `config/contracts/gold/`.

Every proposed table carries assessment identity, evidence cutoff, baseline, rule version, analytical contract version, Gold run identity, and evidence status unless it is a shared reference table.

## Shared context — DE-07B prerequisite

| Name | Grain | Primary key | Purpose |
| --- | --- | --- | --- |
| gold_assessment_context | One assessment identity | assessment_key | Period, date, cutoff, baseline, restatement, versions |
| gold_date | One calendar date | date_key | Calendar |
| gold_transformation_run | One Gold execution | gold_run_id | Execution identity |
| gold_business_rule_version | One rule set | rule_version_id | Versioned unused, taxonomy, policy, and KPI rules |
| dim_workspace_as_of | Workspace as of assessment | workspace_as_of_id | Historical workspace attributes |
| dim_content_as_of | Report as of assessment | content_as_of_id | Historical report attributes |
| dim_semantic_model_as_of | Model as of assessment | model_as_of_id | Historical model attributes |
| dim_principal_as_of | Principal as of assessment | principal_as_of_id | Historical principal attributes |
| dim_capacity_as_of | Capacity as of assessment | capacity_as_of_id | Historical capacity attributes |
| dim_gateway_as_of | Gateway as of assessment | gateway_as_of_id | Historical gateway attributes |

## Inventory and governance — DE-07B

| Name | Grain | Sources | Notes |
| --- | --- | --- | --- |
| fact_content_lifecycle | Content item and assessment | content_lifecycle_observation after correction | Age comes from lifecycle, not scanner created date |
| fact_content_inactivity | Content item and assessment | lifecycle, attribution, coverage | Reusable inactivity, not only 90-day unused |
| fact_activity_attribution | Attribution and assessment | activity_attribution, activity_event | Missing or conflicting binding remains incomplete |
| fact_ownership_state | Ownership row and assessment | ownership_assignment after correction | Requires owner_status and effective dates |
| fact_workspace_access_state | Access assignment and assessment | workspace_role_assignment | Direct-user and admin analysis |
| fact_item_permission_state | Item permission and assessment | artifact_permission_assignment | Personal sharing |
| fact_governance_exception | Exception and assessment | governance_exception after correction | Typed, approved, effective-dated |
| fact_approved_external_admin | Admin approval and assessment | approved_external_admin after correction | Workspace-scoped |
| fact_workspace_governance_classification | Workspace and assessment | access, tags, exceptions | Versioned classification, not a score |

## Model health and reliability — DE-07C

| Name | Grain | Sources |
| --- | --- | --- |
| fact_freshness_requirement | Model requirement | freshness_requirement after correction |
| fact_model_refresh_state | Model and assessment | refresh_event, freshness requirement |
| fact_refresh_event | Refresh event and assessment | refresh_event |
| fact_report_model_binding | Binding and assessment | report_model_binding |
| fact_model_reuse_state | Model and assessment | bindings and exceptions |
| fact_gateway_architecture | Model architecture | gateway_architecture_assignment |
| fact_gateway_availability_interval | Gateway interval | gateway_availability_interval |
| fact_incident | Incident and assessment | incident, incident_observation |
| fact_capacity_utilization_hour | Capacity hour | capacity_utilization_observation |

## Adoption and FinOps — DE-07D

| Name | Grain | Sources |
| --- | --- | --- |
| fact_adoption_period | Assessment period | activity events and coverage |
| fact_endorsed_consumption | View event and assessment | activity and historical endorsement |
| fact_workspace_attention | Workspace and assessment | report views |
| fact_license_assignment | Principal, SKU, assessment | user_license_assignment |
| fact_user_entitlement | Principal and assessment | license assignment and optional service plans |
| fact_workspace_workload_requirement | Workspace requirement | workload_requirement after correction |
| fact_workspace_placement | Workspace and assessment | workspace_capacity_assignment, capacity observation |
| fact_expenditure | Expenditure period | license_expenditure, capacity_expenditure after period_end restore |
| fact_capacity_efficiency | Capacity and assessment period | utilization hours and expenditure |

## Evidence and assessment outputs — DE-07E

| Name | Grain |
| --- | --- |
| fact_evidence_sufficiency | Analytical result and assessment |
| fact_assessment_kpi | KPI and assessment |
| fact_kpi_contribution | KPI, entity, and assessment |
| fact_assessment_evidence_coverage | KPI and assessment |

## Consumption views

`vw_content_inactivity_distribution`, `vw_unused_content_investigation`, `vw_stale_models_and_reports`, `vw_orphaned_content`, `vw_workspace_access`, `vw_governance_exceptions`, `vw_model_reuse`, `vw_refresh_trends`, `vw_gateway_availability`, `vw_incident_history`, `vw_capacity_utilization`, `vw_adoption_trends`, `vw_licensing_placement`, `vw_commercial_efficiency`, `vw_evidence_completeness`.

## Common contract fields

For each table the machine-readable catalog records domain, purpose, grain, keys, Silver sources, historical context, transformations, aggregation, additivity, units, completeness, null and zero semantics, business-rule and configuration dependencies, provenance, publication eligibility, consumers, implementation phase, and independent validation strategy. Detailed per-table narratives are in this catalog and the metric contracts. Column-level contracts are in `column-schemas.json`.

## Measures

- Additive: event counts, operation counts, expenditure amounts, available minutes.
- Semi-additive: capacity provisioned minutes across time, inventory counts as of a date.
- Non-additive: rates, ratios, distinct users, concentration, unused-cost estimates.

## Null and zero

Null means missing or not applicable according to evidence status. Zero means observed zero when evidence is present. CU-seconds remain null unless supplied.

## Publication

Proposed Gold publication uses actual generated fictional outputs after implementation. DE-07A publishes contracts and investigation evidence only.
