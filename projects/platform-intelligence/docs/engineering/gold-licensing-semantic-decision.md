# D-07-LIC-01 Workload-to-License Alignment

Status: owner decision required. DE-07A does not change the official KPI.

## Approved legacy definition

Workspaces that meet both the license requirement and the capacity placement requirement. License details must exist for named users. Unclassified workspaces above 10 percent make the KPI unavailable. Placement alone is not licensing compliance.

Legacy implementation reads `license_detail` from historical `graph.license_details`, treats `POWER_BI_PRO` as named-user entitlement, and evaluates historical workspace capacity placement. Unattended `license_details` acquisition is unsupported.

## Supported evidence now standardized

- User assigned licenses
- License assignment states
- Subscribed SKUs
- Assignment origins
- Available service plan definitions
- Available disabled-plan evidence
- Historical assignment observations

Historical Silver v2 currently contains 528 assignment rows for 12 principals, all `legacy_license_details` and `POWER_BI_PRO`. Historical `license_service_plan` rows: 0. Historical `principal_service_plan_observation` rows: 528, derived from legacy payloads. Integration fixtures show direct and group origins and an error assignment state. SKU assignment is not product usage.

Silver v2 `workload_requirement` currently retains `required_sku` and drops `capacity_placement`. Bronze still contains both fields for 23 workspaces.

December 15 legacy actual: 6 / 15 = 0.4.

## Option A — Preserve existing business semantics

Business definition: unchanged combined alignment metric.

Required evidence: named-user SKU assignment equivalent to Pro, historical workload license requirement, historical capacity placement, access principals, approved placement exceptions.

Supported acquisition: historical replay can use standardized legacy license details. Future unattended acquisition uses assigned licenses and subscribed SKUs. Unattended `license_details` remains unsupported.

Historical reproducibility: possible for `kinfield-evidence-4` if assignment evidence and restored capacity placement are present.

Numerator and denominator: aligned eligible workspaces / eligible classified workspaces.

Missing evidence: missing license evidence is unknown, not aligned.

Multiple assignment origins: count a principal once if any valid Pro assignment exists.

Disabled service plans: not required for the current Pro SKU check.

Capacity-based consumption: `capacity_consumer` workspaces do not require named-user Pro.

Named-user licensing: every user workspace member must have Pro evidence.

Historical placement: required. Currently dropped from Silver v2.

Expected analytical differences: none if equivalent SKU evidence is used.

Migration impact: restore `capacity_placement`; map assigned licenses to the existing Pro check.

Advantages: preserves the approved KPI.

Disadvantages: SKU presence is coarser than service-plan entitlement.

## Option B — Refine entitlement evaluation

Business definition: evaluate workload-specific entitlement using SKU and service plans where available. Unknown entitlement remains distinct from noncompliance.

This would materially change the existing KPI if service-plan failure or disabled Power BI plans could fail a workspace that currently passes on Pro SKU presence.

Historical reproducibility is limited because historical SKU payloads lacked service plans.

Recommendation: do not adopt Option B as the official KPI without a separate owner decision.

## Option C — Separate licensing and placement intelligence

Produce reusable Gold classifications for user entitlement and workspace capacity placement. The official KPI may remain the combined alignment metric, or a later owner decision may split it.

This is the recommended Gold architecture. It does not by itself change the official KPI.

## Fictional illustration

Workspace `106ff32d-b2a9-54a9-aee3-aa86da05d57a` requires `named_user_power_bi` and Bronze placement `dedicated`. Silver v2 currently stores only `required_sku=named_user_power_bi`. A user with two Pro assignment origins is one licensed user. A capacity-consumer workspace such as `bfa6e158-2f7f-52fa-b4c7-fdd8c4e458ee` is evaluated on placement, not named-user Pro. Missing assignment evidence is unknown entitlement, not a licensed or unlicensed fact.

## Recommendation

Adopt Option C for Gold architecture and Option A for the official KPI until the owner approves a definition change.

- Gold publishes distinct entitlement and placement classifications.
- The official Workload-to-License Alignment KPI remains the combined metric.
- Historical assessments continue to use standardized historical assignment evidence.
- Future unattended runs use supported assigned-license acquisition.
- Service plans refine entitlement only when returned; absence of service plans is unknown plan detail, not automatic noncompliance.
- Do not implement unsupported unattended `license_details`.
- Do not inflate licensed-user counts through assignment-origin duplication.
- Do not equate SKU assignment with actual product usage.

Do not select or implement a changed official licensing KPI without explicit owner approval.
