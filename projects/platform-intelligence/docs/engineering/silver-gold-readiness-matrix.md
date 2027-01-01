# Silver Gold readiness matrix

This assessment is independent of Gold implementation status. KPI values were not recalculated. Gold remains on legacy Silver. Evidence readiness does not prove analytical result equivalence.

DE-07A.1 restored the supplementary attributes that DE-07A identified as Silver defects.

| KPI | Classification | Required restored or existing evidence | Remaining limitation | Gold responsibility |
| --- | --- | --- | --- | --- |
| Unused content rate | Ready with documented evidence limitations | Lifecycle timestamps, activity coverage, attribution including unresolved outcomes | One unresolved ExportReport model attribution; unresolved is not unused | Apply 90-day rule and eligibility |
| Stale-content rate | Ready with documented evidence limitations | `refresh_dependent`, freshness class, thresholds, refresh history | Historical freshness effective dates were not supplied | Apply freshness thresholds |
| Orphaned content rate | Ready with documented evidence limitations | Ownership status, kind, effective dates | Employment observations remain unavailable; registry status is sufficient for the existing contract | Classify orphaned ownership |
| Individual access policy violation rate | Ready for Gold implementation | Access roles and typed exceptions | None material | Apply policy and exception scope |
| Personal workspace sharing rate | Ready for Gold implementation | Workspace type, roles, item permissions with effective dates | None material | Apply sharing rule |
| Non-compliant workspace rate | Ready with documented evidence limitations | Roles, tags, typed exceptions | Metadata tenant settings remain limited | Apply compliance rule |
| Elevated access sprawl | Ready with documented evidence limitations | Roles and workspace-scoped approved admins | Historical approval status and role scope were not supplied | Apply approval scope |
| Refresh failure rate | Ready for Gold implementation | Refresh events and completeness | None material | Apply incomplete-history handling |
| Long-running refresh rate | Ready with documented evidence limitations | Refresh timestamps and duration thresholds | Historical freshness effective dates were not supplied | Apply duration thresholds |
| Model reuse rate | Ready for Gold implementation | Bindings and typed single-report exceptions | None material | Aggregate reuse |
| Gateway dependency rate | Ready with documented evidence limitations | Gateway architecture | Unattended Get Gateways unsupported | Apply dependency rule |
| Incident frequency | Ready for Gold implementation | Incident observations | None material | Apply frequency definition |
| Gateway availability | Ready for Gold implementation | Gateway intervals | None material | Apply coverage exclusions |
| Capacity throttling rate | Ready for Gold implementation | Delayed and rejected counts | None material | Apply official rate |
| Active monthly users | Ready for Gold implementation | Consumption events and coverage | None material | Apply monthly window |
| Endorsed content consumption | Ready for Gold implementation | Activity and endorsement observations | None material | Apply endorsement timing |
| Consumption-to-creation ratio | Ready for Gold implementation | Activity taxonomy | None material | Apply ratio definition |
| Concentration of attention | Ready for Gold implementation | Consumption by artifact | None material | Apply concentration calculation |
| Cost per active user | Ready with documented evidence limitations | Expenditure period start and end, active users | Demonstration dollars; Gold owns partial-month allocation | Allocate commercial periods |
| Unused capacity cost | Ready with documented evidence limitations | Utilization and expenditure periods | CU-seconds not supplied | Estimate unused cost; not recoverable savings |
| Capacity utilization efficiency | Ready with documented evidence limitations | Utilization percentage and minutes | CU-seconds not supplied | Apply efficiency definition |
| Workload-to-license alignment | Ready with documented evidence limitations | License assignment, workload license requirement, restored capacity placement, historical workspace placement | Option B deferred; unattended `license_details` unsupported | Preserve combined official KPI; separate entitlement and placement intelligence |

## Resolved Silver blockers

- Ownership status and effective dates
- Lifecycle timestamps
- Refresh dependency and duration thresholds
- Typed exceptions
- Approved-admin workspace scope
- Workload capacity placement
- Expenditure period end
- Verified event-level attribution where source semantics support it

## Remaining Silver blockers

None identified that prevent DE-07B from beginning after owner acceptance.

## Genuine acquisition limitations

- Employment observations
- CU-seconds
- Historical service plans
- Unattended `license_details`
- Unattended Get Gateways
- XMLA and Get Pages
- Field-level, measure-level, visual-level, and page-level consumption
- Unverified `DatasetId` semantics for non-`ViewReport` report operations

## Remaining owner decisions

No additional owner decision is required to begin DE-07B after acceptance of DE-07A.1. Option B remains deferred. A later tenant-state baseline remains a separate decision.
