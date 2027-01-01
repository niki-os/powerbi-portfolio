# D-07-LIC-01 Workload-to-License Alignment

Status: approved. Options A and C. Option B deferred.

## Approved decision

Preserve the existing official combined Workload-to-License Alignment KPI.

Design separate reusable entitlement and placement intelligence for Gold.

Do not change official entitlement evaluation using service plan evidence in this phase.

## Approved legacy definition

Workspaces that meet both the license requirement and the capacity placement requirement. License details must exist for named users. Unclassified workspaces above 10 percent make the KPI unavailable. Placement alone is not licensing compliance.

Legacy implementation reads `license_detail` from historical `graph.license_details`, treats `POWER_BI_PRO` as named-user entitlement, and evaluates historical workspace capacity placement. Unattended `license_details` acquisition is unsupported.

## Evidence now standardized

- User assigned licenses
- License assignment states
- Subscribed SKUs
- Assignment origins
- Available service plan definitions
- Available disabled-plan evidence
- Historical assignment observations
- Workload license requirement
- Workload capacity placement
- Historical workspace-capacity assignments

Historical Silver v2 contains 528 assignment rows for 12 principals, all `legacy_license_details` and `POWER_BI_PRO`. Historical `license_service_plan` rows: 0. Historical `principal_service_plan_observation` rows: 528, derived from legacy payloads. SKU assignment is not product usage.

December 15 legacy actual remains 6 / 15 = 0.4. DE-07A.1 did not recalculate the official KPI.

## Option A — Preserve existing business semantics

Approved for the official KPI.

Required evidence: named-user SKU assignment equivalent to Pro, historical workload license requirement, historical capacity placement, access principals, approved placement exceptions.

Supported acquisition: historical replay can use standardized legacy license details. Future unattended acquisition uses assigned licenses and subscribed SKUs. Unattended `license_details` remains unsupported.

Missing evidence: missing license evidence is unknown, not aligned.

Multiple assignment origins: count a principal once if any valid Pro assignment exists.

Capacity-based consumption: `capacity_consumer` workspaces do not require named-user Pro.

## Option B — Refine entitlement evaluation

Deferred. This would materially change the existing KPI if service-plan failure or disabled Power BI plans could fail a workspace that currently passes on Pro SKU presence.

## Option C — Separate licensing and placement intelligence

Approved for Gold architecture.

Gold will publish distinct entitlement and placement classifications. The official KPI remains the combined alignment metric.

## Implementation constraints

- Do not implement Gold entitlement or placement classifications in DE-07A.1.
- Do not require historical service plan evidence for the official KPI.
- Retain service plan evidence for reusable entitlement intelligence.
- Distinguish supported enterprise acquisition from historical legacy evidence.
- Do not inflate licensed-user counts through assignment-origin duplication.
- Do not equate SKU assignment with actual product usage.
