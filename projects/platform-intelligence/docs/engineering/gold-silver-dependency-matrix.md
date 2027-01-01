# Gold Silver dependency matrix

Contract status: approved architecture, production Gold not implemented.

The 64 legacy compatibility mappings remain in `legacy_silver_compat_map`. This matrix extends them from existing Gold calculations to corrected Silver v2 and proposed Gold contracts.

Machine-readable matrix: `config/contracts/gold/dependency-matrix.json`.

| Existing Gold calculation | Corrected Silver v2 evidence | Proposed Gold | Silver correction required |
| --- | --- | --- | --- |
| unused_content | lifecycle timestamps, activity, attribution, coverage | lifecycle, inactivity, attribution facts | Restored |
| stale_content | freshness requirement including refresh_dependent, refresh events | freshness and refresh-state facts | Restored |
| orphaned_content | ownership assignment including owner_status and effective dates | ownership state | Restored |
| individual_access | workspace roles, typed exceptions | access and exception facts | Restored |
| personal_sharing | workspace roles, item permissions with effective dates | access and permission facts | Restored permission dates |
| non_compliant_workspace | roles, workspace tags, typed exceptions | governance classification | Restored |
| elevated_access | roles, workspace-scoped approved external admins | access and admin facts | Restored |
| refresh_failure | refresh events, completeness | refresh event fact | No |
| long_running | refresh events, duration thresholds | refresh and freshness facts | Restored |
| model_reuse | bindings, typed exceptions | binding and reuse facts | Restored exception type |
| gateway_dependency | architecture assignment, model observation | gateway architecture fact | No |
| incident_frequency | incident, incident observation | incident fact | No |
| gateway_availability | gateway intervals | gateway interval fact | No |
| capacity_throttling | capacity utilization | capacity hour fact | No |
| active_monthly_users | activity events and coverage | adoption period fact | No |
| endorsed_content_consumption | activity, report observations | endorsed consumption fact | No |
| consumption_to_creation | activity classification | adoption period fact | No |
| concentration_of_attention | activity events | workspace attention fact | No |
| cost_per_active_user | expenditures with period_end, activity | expenditure and adoption facts | Restored |
| unused_capacity_cost | utilization, capacity expenditure with period_end | efficiency and expenditure facts | Restored |
| capacity_utilization_efficiency | utilization | efficiency fact | No |
| workload_to_license_alignment | license assignment, workload requirement including capacity_placement, capacity assignment | entitlement, placement, requirement facts | Restored |
| scoring critical conditions | incidents, capacity, gateway, access, scoped admins | Gold analytical facts in DE-07E | Restored admin workspace scope |
| Power BI Platform Intelligence | exported Gold and scoring tables | as-of dimensions and assessment outputs | No Power BI change in DE-07A.1 |

## Attribution dependency

Proposed Gold inactivity and unused-content facts must consume `activity_attribution` with attribution rule `silver-attribution-de07a1-1`. Unresolved attribution remains incomplete evidence. Event-level attribution does not create structural bindings.

## Remaining KPI evidence limitations

Employment observations remain unavailable. CU-seconds remain unavailable. Field-level, measure-level, visual-level, and page-level consumption remain unsupported. Unattended `license_details` and Get Gateways remain unsupported acquisition interfaces. Historical freshness and workload sources did not supply effective dates.
