# Silver license entitlement contract

## Structures

- `license_sku`: subscribed SKU observation
- `license_service_plan`: SKU-to-service-plan relationship
- `user_license_assignment`: principal-to-SKU assignment, origin, and state
- `principal_service_plan_observation`: principal, SKU, and service-plan entitlement observation

## Distinctions

- A SKU includes a service plan.
- A principal has an assigned SKU.
- A service plan is explicitly disabled.
- Service-plan state is unknown when disabled-plan evidence is absent.
- An assignment may be active or in error.
- Multiple assignment origins are retained and are not counted as extra licensed users.

Effective entitlement is not inferred when assignment evidence is insufficient. SKU assignment is not product usage.

## Acquisition limits

Unattended `graph.license_details` remains unsupported. Historical replay `license_details` evidence is standardized as `legacy_license_details` compatibility. Six historical users have complete-empty license details; Silver records `complete_empty` rather than fabricating assignment rows. Legacy Silver stored 264 placeholder rows with null SKU for those users.

Metadata and historical subscribed SKU payloads did not include service plans. Integration fixtures did.

## DE-07

Workload-to-License Alignment remains decision D-07-LIC-01. The KPI was not changed.
