# Analytical source coverage

Documentation access date: 29 December 2026.

This mapping does not change KPI definitions, scoring policies, Gold calculations, or semantic model measures. Proposed source changes that would alter evidence contracts are flagged for later approval.

## Analytical domains

| Domain | Required sources | Optional enrichment | Limitations |
| --- | --- | --- | --- |
| Inventory Intelligence | Fabric workspaces, scanner, lifecycle evidence, activity | Admin reports/datasets, Fabric items, Preview admin items | Power BI inventory is not full Fabric coverage |
| Governance Intelligence | Workspace access, Graph users, policy, exceptions | Groups, memberships, item users, tenant settings | Effective access is inferred |
| Semantic Model Intelligence | Scanner models, refresh history or refreshables, freshness policy | Datasources, dataflow links, schema scan | Refreshables aggregates are not execution history |
| Operational Intelligence | Refresh, incidents, gateway availability, capacity telemetry | Capacity state events | Incidents are external |
| Adoption Intelligence | Activity events, lifecycle, adoption targets | Graph users | 28-day activity retention |
| Capacity and FinOps | Capacities, expenditure, utilization evidence | SKU inventory, Real-Time hub | SKU is not cost |
| Workspace discovery | Fabric admin workspaces, modified workspaces | Admin groups | Current-state versus snapshot history |
| Content discovery | Scanner, Fabric items | Admin content lists | Viewer role or Preview |
| Content reuse | Report-to-model bindings | Admin reports | Historical binding authority remains the approved snapshot |
| Content lifecycle | Lifecycle contract, snapshots, activity | Admin created dates | Model created date is not treated as reliable in current docs |
| Platform optimization | Gold/scoring consumers | Expanded inventory and telemetry | Scoring remains downstream |

## Current 22 KPIs

| KPI | Required source contracts | Proposed change impact |
| --- | --- | --- |
| Unused content rate | Activity events, lifecycle, scanner inventory, consumption classification | None in DE-02. Preview unused-artifacts API must not replace the approved methodology |
| Stale-content rate | Refresh history or equivalent completed refresh evidence, freshness requirements | Refreshables can supplement inventory. Replacing execution history would change the evidence contract and needs approval |
| Orphaned content rate | Ownership registry, Graph users | Later owner-field mapping needs approval |
| Individual access policy violation rate | Workspace access, governance policy | Group expansion would change counts and needs approval |
| Personal workspace sharing rate | Workspace access, item permissions, workspace type | Same |
| Non-compliant workspace rate | Access, tags, Graph users | Fabric workspace tags already exist |
| Elevated access sprawl | Access, Graph users, approved external admins | Guest detection depends on identity attributes |
| Refresh failure rate | Refresh execution history | Refreshables failure counts are a different grain |
| Long-running refresh rate | Refresh execution timestamps, freshness requirements | Same |
| Model reuse rate | Scanner bindings | Admin reports could enrich, not silently replace |
| Gateway dependency rate | Scanner gateway ids, gateway architecture | Datasource APIs can enrich gateway ids |
| Incident frequency | Incidents | Unchanged |
| Gateway availability | Gateway availability intervals | Unchanged. Get Gateways is not history |
| Capacity throttling rate | Capacity performance evidence | Telemetry adapters later. Not Get Capacities |
| Active monthly users | Activity ViewReport, complete daily extracts | Unchanged |
| Endorsed content consumption | Activity plus snapshot endorsement | Scanner endorsement remains required |
| Consumption-to-creation ratio | Activity creates and views | Unchanged |
| Concentration of attention | Activity views, eligible workspaces | Unchanged |
| Cost per active user | Expenditure, active users | Unchanged. Licenses are not cost |
| Unused capacity cost | Capacity performance, capacity expenditure | Unchanged |
| Capacity utilization efficiency | Capacity performance | Unchanged |
| Workload-to-license alignment | License evidence, workload requirements, capacity placement | Replacing licenseDetails with assignedLicenses would change the current KPI evidence wording and needs approval before implementation |

## Historical reproducibility

Current KPI calculations remain bound to `kinfield-evidence-4` and the approved scoring policy. DE-02 does not generate a new evidence version. Later source additions must preserve historical Bronze or publish a new evidence version under Decision 5.

## Future opportunities

Group-aware access, tenant Fabric item inventory, refreshable coverage, datasource lineage, tenant settings, and capacity events enable governance and FinOps analysis beyond the current scorecard. Those opportunities do not authorize KPI or scoring changes in this phase.
