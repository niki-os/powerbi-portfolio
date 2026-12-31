# Silver licensing Gold compatibility

## Current Gold dependency

The existing Workload-to-License Alignment KPI consumes legacy `license_detail` rows produced from delegated `graph.license_details`.

## Supported unattended evidence

Silver v2 now standardizes `graph.user_license_assignments` and `graph.subscribed_skus`.

| Concern | Legacy license details | Supported unattended acquisition |
| --- | --- | --- |
| Principal identity | User path identifier | Graph user `id` |
| SKU identity | `skuId`, `skuPartNumber` | `skuId` on assignment; part number from subscribed SKUs |
| Assignment origin | Not distinguished | Direct versus group via `assignedByGroup` |
| Assignment state | Presence of a license-detail row | `licenseAssignmentStates.state` and error |
| Disabled plans | Available on some payloads | Standardized on `principal_service_plan_observation` when returned |
| Historical coverage | Snapshot extracts | Observation history |

## Compatibility finding

The new structures preserve principal, SKU, assignment origin, assignment state, and supported service-plan evidence. Historical replay `license_details` evidence is standardized as legacy compatibility. Unattended `license_details` acquisition remains unsupported. Complete-empty license details are recorded as completeness, not as placeholder assignment rows.

## DE-07 decision

Whether `assignedLicenses` plus `licenseAssignmentStates` is sufficient for the approved KPI, or whether the KPI evidence wording must change, remains an owner decision. The KPI was not modified in DE-06E.
