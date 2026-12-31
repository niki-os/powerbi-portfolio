# Silver Gold readiness matrix

This is a readiness assessment only. KPI values were not recalculated. Gold remains on legacy Silver.

| KPI | Silver v2 evidence | Readiness | Remaining DE-07 work |
| --- | --- | --- | --- |
| Unused content rate | Activity events, taxonomy, coverage, attribution | Partial | 90-day unused rule, inactivity buckets, official rate |
| Stale-content rate | Refresh, freshness requirements, lifecycle | Partial | Gold freshness thresholds |
| Orphaned content rate | Ownership, employment, directory state | Partial | Orphan classification |
| Individual access policy violation rate | Access assignments, policy, exceptions | Partial | Compliance judgment |
| Personal workspace sharing rate | Workspace type and access | Partial | Gold sharing rule |
| Non-compliant workspace rate | Tenant settings, policy, exceptions | Partial | Compliance judgment |
| Elevated access sprawl | Workspace roles and permissions | Partial | Sprawl definition |
| Refresh failure rate | Refresh events and history completeness | Partial | Official rate and incomplete-history handling |
| Long-running refresh rate | Refresh timestamps and duration view | Partial | Duration threshold |
| Model reuse rate | Report-model bindings | Sufficient standardized evidence | Gold aggregation |
| Gateway dependency rate | Gateway references and inventory | Partial | Unsupported Get Gateways; metadata inventory empty |
| Incident frequency | Incident identities and observation history | Partial | Official frequency; status lives on completeness |
| Gateway availability | Availability intervals | Partial | Coverage and maintenance exclusions |
| Capacity throttling rate | Delayed and rejected operation counts | Partial | Official rate and critical threshold |
| Active monthly users | Consumption events and actors | Partial | Monthly window and identity rules |
| Endorsed content consumption | Consumption plus lifecycle/endorsement | Partial | Endorsement eligibility |
| Consumption-to-creation ratio | Taxonomy classifications | Partial | Gold ratio definition |
| Concentration of attention | Consumption events by artifact | Partial | Concentration calculation |
| Cost per active user | Commercial records and active users | Partial | Cost allocation and active-user definition |
| Unused capacity cost | Capacity telemetry and expenditure | Partial | Unused-cost formula |
| Capacity utilization efficiency | Capacity operation counts | Partial | Efficiency formula |
| Workload-to-license alignment | Graph assignments, SKUs, workload requirements | Semantic decision required | DE-07 licensing compatibility decision |

## Summary

- Sufficient standardized evidence: model reuse rate.
- Partial evidence: most operational KPIs now have standardized Silver facts, but Gold logic is still required.
- Additional acquisition: gateway inventory on the metadata baseline; employment status on the metadata baseline; unattended license details remain unsupported.
- Semantic compatibility: workload-to-license alignment.
- DE-07 remains responsible for KPI calculation, Gold cutover, and owner decisions.
