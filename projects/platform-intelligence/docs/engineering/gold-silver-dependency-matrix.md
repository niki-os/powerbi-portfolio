# Gold Silver dependency matrix

Contract status: proposed.

The 36 legacy compatibility mappings remain in `legacy_silver_compat_map`. This matrix extends them from existing Gold calculations to Silver v2 and proposed Gold contracts.

Machine-readable matrix: `config/contracts/gold/dependency-matrix.json`.

| Existing Gold calculation | Silver v2 evidence | Proposed Gold | Silver correction required |
| --- | --- | --- | --- |
| unused_content | lifecycle, activity, attribution, coverage | lifecycle, inactivity, attribution facts | Yes, restore lifecycle timestamps |
| stale_content | freshness requirement, refresh events | freshness and refresh-state facts | Yes, restore refresh_dependent |
| orphaned_content | ownership assignment | ownership state | Yes, restore owner_status and effective dates |
| individual_access | workspace roles, exceptions | access and exception facts | Yes, restore typed exceptions |
| personal_sharing | workspace roles, item permissions | access and permission facts | No |
| non_compliant_workspace | roles, workspace tags, exceptions | governance classification | Yes, restore typed exceptions |
| elevated_access | roles, approved external admins | access and admin facts | Yes, restore workspace_id |
| refresh_failure | refresh events, completeness | refresh event fact | No |
| long_running | refresh events, freshness requirement | refresh and freshness facts | Yes, restore duration threshold |
| model_reuse | bindings, exceptions | binding and reuse facts | Yes, restore exception type |
| gateway_dependency | architecture assignment, model observation | gateway architecture fact | No |
| incident_frequency | incident, incident observation | incident fact | No |
| gateway_availability | gateway intervals | gateway interval fact | No |
| capacity_throttling | capacity utilization | capacity hour fact | No |
| active_monthly_users | activity events and coverage | adoption period fact | No |
| endorsed_content_consumption | activity, report observations | endorsed consumption fact | No |
| consumption_to_creation | activity classification | adoption period fact | No |
| concentration_of_attention | activity events | workspace attention fact | No |
| cost_per_active_user | expenditures, activity | expenditure and adoption facts | Yes, restore period_end |
| unused_capacity_cost | utilization, capacity expenditure | efficiency and expenditure facts | Yes, restore period_end |
| capacity_utilization_efficiency | utilization | efficiency fact | No |
| workload_to_license_alignment | license assignment, workload requirement, capacity assignment | entitlement, placement, requirement facts | Yes, restore capacity_placement |
| scoring critical conditions | incidents, capacity, gateway, access, admins | Gold analytical facts in DE-07E | Yes, restore admin workspace scope |
| Power BI Platform Intelligence | exported Gold and scoring tables | as-of dimensions and assessment outputs | No Power BI change in DE-07A |

## Remaining KPI evidence limitations

Silver v2 preserves activity, refresh events, gateway intervals, capacity telemetry, incidents, bindings, and historical license assignments. It does not currently preserve several supplementary attributes required by the approved KPI implementations. Those attributes remain in Bronze. Identity reconciliation alone is not evidence sufficiency.

Employment observations remain unavailable. CU-seconds remain unavailable. Field-level, measure-level, visual-level, and page-level consumption remain unsupported. Unattended `license_details` and Get Gateways remain unsupported acquisition interfaces.
