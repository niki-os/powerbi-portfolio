# Silver Gold readiness matrix

This assessment is independent of Gold implementation status. KPI values were not recalculated. Gold remains on legacy Silver.

DE-07A update: identity reconciliation is not sufficient. Actual Silver v2 tables currently omit several Gold-critical supplementary attributes that remain in Bronze. The DE-06F classifications below are retained as historical DE-06F findings. Current KPI readiness is in `DE-07A-feasibility-validation-results.md`.

Readiness dimensions are reported separately from the overall classification.

| KPI | Classification | Schema | Transform | Independent validation | Historical evidence | Acquisition / semantic notes |
| --- | --- | --- | --- | --- | --- | --- |
| Unused content rate | Ready for Gold implementation | Yes | Yes | Yes | Activity and coverage present | Gold owns the 90-day rule |
| Stale-content rate | Ready with documented evidence limitations | Yes | Yes | Yes | Refresh and freshness present | Gold owns freshness thresholds |
| Orphaned content rate | Ready with documented evidence limitations | Yes | Yes | Yes | Ownership present; employment rows absent | Employment acquisition missing |
| Individual access policy violation rate | Ready for Gold implementation | Yes | Yes | Yes | Access and exceptions present | Gold owns compliance judgment |
| Personal workspace sharing rate | Ready for Gold implementation | Yes | Yes | Yes | Workspace type and access present | Gold owns sharing rule |
| Non-compliant workspace rate | Ready with documented evidence limitations | Yes | Yes | Yes | Historical policy evidence present | Metadata tenant settings limited |
| Elevated access sprawl | Ready for Gold implementation | Yes | Yes | Yes | Roles and permissions present | Gold owns sprawl definition |
| Refresh failure rate | Ready for Gold implementation | Yes | Yes | Yes | 2,881 refresh events | Gold owns incomplete-history handling |
| Long-running refresh rate | Ready for Gold implementation | Yes | Yes | Yes | Start and end times present | Gold owns duration threshold |
| Model reuse rate | Ready for Gold implementation | Yes | Yes | Yes | Bindings present | Gold owns aggregation |
| Gateway dependency rate | Ready with documented evidence limitations | Yes | Yes | Yes | Historical gateway evidence present | Unattended Get Gateways unsupported |
| Incident frequency | Ready for Gold implementation | Yes | Yes | Yes | Incident observations present | Gold owns frequency definition |
| Gateway availability | Ready for Gold implementation | Yes | Yes | Yes | 12,432 intervals | Gold owns coverage exclusions |
| Capacity throttling rate | Ready for Gold implementation | Yes | Yes | Yes | Delayed/rejected counts present | Gold owns official rate |
| Active monthly users | Ready for Gold implementation | Yes | Yes | Yes | Consumption events present | Gold owns monthly window |
| Endorsed content consumption | Ready for Gold implementation | Yes | Yes | Yes | Lifecycle observations present | Gold owns eligibility |
| Consumption-to-creation ratio | Ready for Gold implementation | Yes | Yes | Yes | Taxonomy present | Gold owns ratio definition |
| Concentration of attention | Ready for Gold implementation | Yes | Yes | Yes | Consumption by artifact present | Gold owns concentration calculation |
| Cost per active user | Ready with documented evidence limitations | Yes | Yes | Yes | Commercial records present | Gold owns allocation |
| Unused capacity cost | Ready with documented evidence limitations | Yes | Yes | Yes | Utilization and expenditure present | CU-seconds not supplied |
| Capacity utilization efficiency | Ready with documented evidence limitations | Yes | Yes | Yes | Utilization percentage present | CU-seconds not supplied |
| Workload-to-license alignment | Blocked by a semantic decision | Yes | Yes | Yes | Assignment evidence present | D-07-LIC-01 |

## Remaining owner decisions

1. D-07-LIC-01 Workload-to-License Alignment evidence wording.
2. Whether a later tenant-state acquisition baseline may become authoritative after DE-07 validation.

No KPI is blocked by a missing Silver attribute required for DE-06F exit. Remaining gaps are acquisition limitations, Gold calculations, or semantic decisions.
