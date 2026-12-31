# Silver operational evidence contracts

Status: implemented in DE-06E against the approved catalog schemas.

KPI thresholds are not embedded in these contracts.

## Refresh

`refresh_event` is one refresh event. Missing or truncated history does not establish successful refreshes. Completeness is stored separately.

## Gateways

`gateway`, `gateway_observation`, `gateway_availability_interval`, and `gateway_architecture_assignment` preserve inventory, availability, and architecture. Missing observations do not establish availability.

## Capacity

`capacity_observation` stores inventory. `capacity_utilization_observation` stores telemetry. Missing telemetry does not establish idle capacity.

## Licensing

Preserve assigned SKU, assignment source, assignment state, service plan where available, product entitlement, commercial expenditure, and capacity consumption as distinct facts. SKU assignment does not imply cost or every workload entitlement.

The Workload-to-License Alignment KPI is unchanged in DE-06A. DE-07 must assess whether the standardized evidence satisfies the existing KPI wording.

## Ownership and governance

`ownership_assignment`, `governance_policy`, `governance_exception`, `content_lifecycle_observation`, `freshness_requirement`, `incident`, and `adoption_target` retain supplementary evidence. Missing ownership does not establish orphaned content. Missing permissions do not establish absence of access. Missing endorsement does not establish unendorsed content.

## Tenant settings

`tenant_setting_observation` is designed. Acquisition of tenant settings remains deferred because the current extractor status is `not_implemented`.
