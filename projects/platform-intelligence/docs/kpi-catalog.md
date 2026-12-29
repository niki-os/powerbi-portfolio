# KPI actual catalog

These actuals remain the analytical inputs. Scoring curves and official scores are documented in `docs/scoring-methodology.md`.

The assessment date is the as-of date. Evidence after that date is excluded. A zero denominator is not reported as zero or as a perfect rate.

| KPI | Actual | Official minimum |
| --- | --- | --- |
| Unused content rate | Unused eligible shared reports and models divided by eligible items aged at least 90 days. New items stay out. Qualifying use is classified consumption under `kinfield-activity-ops-1` and unused definition `kinfield-unused-2`. Report consumption attributes the historically bound semantic model when the binding is known. Direct model analysis consumes the model only. Age comes from the lifecycle contract. | Every day in the 90-day window has activity evidence available by the assessment cutoff, and every eligible item has lifecycle evidence. |
| Stale-content rate | Refresh-dependent models whose latest completed refresh is older than the freshness allowance. | A completed refresh with an end time. DirectQuery is excluded. |
| Orphaned content rate | Departed, disabled, or confirmed-absent owners divided by items with an ownership row. | Every shared item has an ownership row. |
| Individual access policy violation rate | Shared workspaces over `max_direct_users` for Member, Contributor, or Viewer users. | Access extracts exist. More than 10 percent missing makes the KPI unavailable. |
| Personal workspace sharing rate | Personal workspaces with a non-owner workspace assignment or item permission, counted once. | Access and item-permission evidence are present. |
| Non-compliant workspace rate | Shared workspaces missing an enabled administrator or the required tag, counted once. | Access and tag evidence are present. |
| Elevated access sprawl | Shared workspaces with an unapproved guest administrator or more than one member administrator. | Access extracts exist. |
| Refresh failure rate | Failed terminal refreshes divided by completed and failed refreshes in the month. | Reconstructed month history is usable. Unknown states are excluded. |
| Long-running refresh rate | Completed refreshes longer than the model duration threshold. | Both timestamps are present. Failed refreshes are excluded. |
| Model reuse rate | Models bound to at least two reports divided by models with at least one binding. | Snapshot bindings. Single-report exceptions and unbound models are excluded. |
| Gateway dependency rate | Cloud-preferred models with a gateway id divided by cloud-preferred models. | Successful scan. Gateway-required and either-architecture models are excluded. |
| Incident frequency | Count of non-duplicate severity 1 or 2 incidents in the configured categories. | Incident file present. December uses the raw count. |
| Gateway availability | Available minutes divided by observed minutes after maintenance is removed. | Unknown or missing minutes are at most 5 percent of net expected time. |
| Capacity throttling rate | Delayed plus rejected operations divided by eligible operations. | Observed hours are at least 90 percent of recorded hours. |
| Active monthly users | Distinct users with a report view in the month. | Every day in the month through the assessment date has an activity extract. |
| Endorsed content consumption | Views of Certified or Promoted reports, using endorsement on or before the view. | Activity is complete and every view joins to an earlier snapshot. |
| Consumption-to-creation ratio | Views divided by creates. Zero creates with positive views leaves the ratio undefined. | Activity is complete. Both counts zero is not applicable. |
| Concentration of attention | Share of eligible workspace views in the top set, including cutoff ties. | Activity is complete and eligible workspaces have views. |
| Cost per active user | Demonstration expenditure divided by active monthly users. | Expenditure and active-user evidence are present, and users are not zero. |
| Unused capacity cost | Estimated unused cost divided by capacity expenditure, after 30 percent headroom. | Unobserved provisioned time is at most 10 percent. The estimate is not recoverable savings. |
| Capacity utilization efficiency | Healthy provisioned minutes divided by observed provisioned minutes. Healthy is 40 through 80 percent. | Observed provisioned time is at least 90 percent. |
| Workload-to-license alignment | Workspaces that meet both the license requirement and the capacity placement requirement. | License details exist for named users, and unclassified workspaces are at most 10 percent. |

Scan results do not carry a semantic-model created date. The original lifecycle contract supplies created and deleted timestamps for reports and models. First observed snapshot date is not used as a creation date. If lifecycle evidence is missing, unused status is withheld.
