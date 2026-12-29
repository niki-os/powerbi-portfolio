# Scenario coverage

This matrix points at source evidence. It does not calculate KPI values or scores. Entity identifiers are in `fixtures/kinfield/scenario-index.json`.

Canonical history is the generated Kinfield fixture tree. Validation-only files live in `fixtures/validation/` and are not ingested by the historical replay.

| KPI | Canonical evidence | Boundary or negative case | Missing evidence |
| --- | --- | --- | --- |
| Unused content rate | Reports created 31 Mar, 1 Apr, and 2 Apr 2026 are 91, 90, and 89 days old on 30 Jun. Lifecycle rows carry those created dates. An older report has views. A December report has a view. A model is viewed only through a downstream report. | Content created 1 Apr receives its first view on 15 Oct. A 1 Dec report has no views. | Canonical 15 Aug activity is absent from the original extract. Recovery is a later ingestion. |
| Stale-content rate | `model-fresh` refreshes inside a day. `model-stale` stops after 14 Jul and resumes 1 Sep. | DirectQuery `model-direct` is not refresh-dependent. | `model-truncated` has more than 60 September refreshes, so an extract returns the latest 60. |
| Orphaned content rate | Active, departed, disabled, service, and group owners. `report-old-used` is reassigned on 1 Oct. `report-plain` becomes a departed owner on 1 Nov. | Confirmed absent ownership on `report-age-91`. | Missing ownership remains in `fixtures/validation/missing-ownership.json`. |
| Individual access policy violation rate | Finance production stays within the direct-user limit. Group access uses a group principal. | Excess direct users and an approved exception workspace. | The 31 Aug access extract for the excess-access workspace is skipped. |
| Personal workspace sharing rate | Owner-only, workspace-level, item-level, and both. Empty permission observations record owner-only reports. Item shares end on 30 Nov. | An approved sharing exception. View activity is not treated as sharing. | Missing permission evidence remains in `fixtures/validation/missing-permission.json`. |
| Non-compliant workspace rate | Tagged workspace with an administrator. | Missing administrator, missing Kinfield-Governed tag, and both together. | An approved structural exception. |
| Elevated access sprawl | Approved internal administrators. Nico is an approved external administrator. | Idris is an unapproved guest administrator on platform production from 15 Jul through 9 Sep, then removed. | Not an empty access list. |
| Refresh failure rate | Completed refreshes, a failed refresh, and later completed refreshes on the same model. | `Unknown` refreshes remain in the history. | Truncated September history. |
| Long-running refresh rate | Completed refreshes below and above the model duration threshold. | A failed refresh with a long elapsed time remains `Failed`. | Unknown refreshes omit `endTime`. |
| Model reuse rate | One model bound to three reports. One model bound to one report. | A single-report exception. `report-rebound` changes model on 1 Oct. | `model-unbound` has no report in inventory. |
| Gateway dependency rate | Cloud-preferred model without a gateway. Gateway-required model with a gateway. | Cloud-preferred model that still has `gatewayId`. | `model-missing-source` omits `gatewayId` on August scans and includes it afterward. |
| Incident frequency | Severity 1 and 2 incidents, including ones opened and resolved inside July. | Severity 3 and 4 incidents. `INC-003` duplicates `INC-001`. | `INC-004` is open on 30 Nov and resolved on 5 Dec. |
| Gateway availability | Available hourly intervals for both production gateways. November west intervals include unavailable and unknown hours. | 16 unavailable hours on 20 Aug for the east gateway. Separate maintenance on 5 Sep. Unknown intervals on 2 May. | Missing gateway intervals remain a validation concern, not a canonical November gap. |
| Capacity throttling rate | Normal hours, delayed hours in October, and rejected hours in November on platform capacity. Interactive and background counts partition the same eligible total. | December platform hours have no rejects. | One operations hour is `telemetry_observed: false`. 3 Jun operations hours are omitted. An invalid operation total exists only in `fixtures/validation/capacity-invalid-operations.json`. |
| Active monthly users | Monthly activity volume changes. Lina views finance and commercial content. Ada views the same report repeatedly. | Mina has no views. December activity stops on 15 Dec. | Blank `UserId` exists only in `fixtures/validation/activity-blank-user.json`. |
| Endorsed content consumption | Certified, Promoted, and unendorsed reports have views. | `report-endorse-later` is unendorsed on 30 Jun and Certified on 31 Oct. Views exist before and after. | `MysteryBadge` exists only in `fixtures/validation/endorsement-unknown.json`. |
| Consumption-to-creation ratio | June finance has views and creates. July commercial drafts have many creates and few views. October finance has many views and one create. | December has views with no creates on the People workspace. April operations sandbox has neither. | The 15 Aug activity gap remains a missing day. |
| Concentration of attention | July views concentrate on one commercial report. October views spread across fillable reports. | Tied-attention reports have equal May view counts. | Operations sandbox has no April views. |
| Cost per active user | Monthly license and capacity demonstration dollars, with a smaller December amount. | December is a 15-day period. | Positive spend with no users is only in `fixtures/validation/license-spend-no-users.json`. |
| Unused capacity cost | Operations hours are low utilization. Finance includes exact 20 and 80 percent hours. Platform November hours are saturated. | Commercial capacity is suspended from 1 Dec and has no December hourly rows or December spend. | The unobserved operations hour is flagged rather than treated as idle. |
| Capacity utilization efficiency | Idle, mid-range, and saturated hours, plus the 20 and 80 percent boundaries. | December platform utilization falls after November. | Missing and `telemetry_observed: false` hours stay visible as coverage gaps. |
| Workload-to-license alignment | Finance requires a named user license and dedicated capacity. Commercial consumer workspaces are separate from that requirement. Unlicensed users have empty license-details responses. | People production requires shared placement while assigned to a dedicated capacity. Ravi is a viewer there without `POWER_BI_PRO`. Either-placement is allowed. | Operations sandbox has no workload row. Missing license extracts remain in `fixtures/validation/missing-license.json`. Commercial capacity is suspended in December. |

## Critical conditions

| Condition | Canonical evidence | Later state |
| --- | --- | --- |
| Open severity-1 incident | `INC-004` opens 20 Nov and is unresolved on 30 Nov. | Resolved 5 Dec, before the 15 Dec assessment. |
| Excessive rejected operations | Platform capacity records more than 100 rejected operations in November. | December hours for that capacity record none. |
| Production gateway outage | East gateway is unavailable for 16 hours on 20 Aug. | Later hours return to available. Maintenance is a separate state. |
| Unauthorized guest administrator | Idris has Admin on platform production from 15 Jul until 10 Sep. Nico is on the approved external administrator list and is not this case. | The 30 Sep access extract no longer includes Idris. |

## Assessment dates

Snapshots exist for 30 Jun, 31 Jul, 31 Aug, 30 Sep, 31 Oct, 30 Nov, and 15 Dec 2026, in addition to weekly Monday snapshots from 6 Apr through 14 Dec.

Canonical 15 Aug activity is absent from the original extract set and is recovered later. The 31 Aug excess-access extract remains an intentional coverage gap. Other assessment dates have activity days and access extracts. Source-evidence gaps are listed in `coverage.json` and in the replay summary. They are not successful empty extracts. Snapshots also exist for 1 Dec and 2 Dec so December views can join to same-day endorsement history.
