# DE-07 implementation plan

DE-07A is architecture only. DE-07B must not begin until the owner approves the proposed Gold architecture and outstanding semantic decisions.

## Shared prerequisites

Before domain implementation:

1. Owner approval of the proposed Gold architecture.
2. Owner decision on targeted Silver corrections for dropped supplementary attributes.
3. Owner decision D-07-LIC-01.
4. Owner decision D-07A-ATTR-01 on unused-content model attribution when historical binding is unknown.
5. Shared Gold context tables and as-of dimensions.

## Targeted Silver corrections

These are material defects. They are not a broad Silver reopen.

| Table | Restore |
| --- | --- |
| ownership_assignment | owner_kind, owner_status, item_type, effective_from, effective_to |
| content_lifecycle_observation | created_at, deleted_at, effective_from, content_type, workspace_id |
| freshness_requirement | refresh_dependent, duration_threshold_minutes, freshness_class |
| governance_exception | exception_type, approval_status, effective_from, effective_to, policy_id |
| approved_external_admin | workspace_id, effective_from |
| workload_requirement | capacity_placement |
| capacity_expenditure | period_end |
| license_expenditure | period_end |

Assign the correction to a targeted Silver repair immediately before DE-07B, or to the start of DE-07B if the owner prefers that packaging. Do not start DE-07B Gold tables that depend on unrestored attributes.

## DE-07B — Inventory Hygiene and Governance & Security

Scope: shared context, inventory, inactivity, ownership, access, exceptions, governance classifications, related views.

Deliverables: implemented tables, independent validators, feasibility-to-production comparison notes.

Acceptance: unused, stale, orphaned, and four governance KPIs can be calculated from Gold facts after Silver correction, without changing official definitions.

## DE-07C — Semantic Model & Data Health and Reliability & Operations

Scope: freshness, refresh, reuse, gateway, incidents, capacity hours.

Acceptance: refresh, reuse, gateway, incident, availability, and throttling measurements independently validated.

## DE-07D — Usage & Adoption Effectiveness and FinOps & Capacity Management

Scope: adoption, endorsement, concentration, licensing, placement, expenditure, capacity efficiency.

Acceptance: adoption and FinOps measurements independently validated. Official licensing KPI remains unchanged unless D-07-LIC-01 approves a change.

## DE-07E — Scoring integration and historical assessment reconciliation

Scope: evidence sufficiency, KPI actuals, contributions, scoring interface, eight historical assessments.

Acceptance: scoring consumes Gold results. Scoring definitions unchanged. Original and restated August coexist.

## DE-07F — Independent validation and controlled cutover

Scope: parallel comparison, publication correspondence, cutover recommendation.

Acceptance: owner acceptance. Legacy remains rollback path.

## DE-07P

Portfolio publication after implementation. Not started in DE-07A.

## Unresolved owner decisions

See the DE-07A decision register in `DE-07A-feasibility-validation-results.md` and `architecture-decision-register.md`.
