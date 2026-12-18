# Evidence coverage

This review uses the canonical Kinfield Bronze history. It does not change that evidence.

## Intentional gaps

| Gap | Effect |
| --- | --- |
| No activity extract for 15 Aug 2026 | Unused content is insufficient on 31 Aug, 30 Sep, and 31 Oct, because each 90-day window includes that day. August active users, endorsed consumption, consumption-to-creation, concentration, and cost per active user are insufficient on 31 Aug. |
| No access extract for the excess-access workspace on 31 Aug | That workspace is unknown for access KPIs on 31 Aug. The missing share stays within the 10 percent rule, so the individual-access actual can still be calculated. |
| Quinn has no license extract | Quinn has no workspace access on the assessment snapshots, so this gap does not by itself block workload alignment. |
| License extracts exist only for users in the license fixture | Several workspace users have no license-details extract. Missing license evidence is not treated as licensed or unlicensed. Workload-to-license alignment is insufficient on every assessment date. |
| `model-unbound` has no ownership row | Missing ownership is not an orphan. The orphaned-content actual is observed, and the official actual is withheld on every assessment date. |
| The incomplete personal workspace has no item-permission observation | Missing permission evidence is not treated as unshared. Personal workspace sharing is insufficient on every assessment date. |
| Refresh extracts can be truncated at 60 rows | Silver reconstructs attempts from earlier snapshots. A month with no refresh attempts is not treated as truncated. |
| West gateway intervals are absent for 1–7 Nov | November gateway availability is insufficient because missing minutes exceed 5 percent of net expected time. |
| A December report view can precede the first snapshot that contains that report | 15 Dec endorsed consumption is insufficient because those views have no endorsement history. |

## Official-actual eligibility

An official KPI actual is produced only when the approved evidence minimum is met. An observed actual can still be stored beside an insufficient status. Missing activity is not zero usage. Missing ownership is not orphaned content. Missing permission evidence is not an unshared workspace. Missing capacity telemetry is not idle time. Missing refresh history is not a successful refresh.

## Proposed evidence decisions

These changes are not applied. They need approval.

1. Recover the 15 Aug activity extract in a later ingestion, and keep the gap only in an isolated validation fixture. That would allow unused-content and August activity KPIs to be assessed without weakening the 90-day rule.
2. Publish empty Graph license-details responses for unlicensed users. An empty response is evidence of no Power BI license. A missing extract is not.
3. Keep the missing ownership row and the incomplete personal-permission extract if the goal is to demonstrate withheld official actuals. If the goal is a complete historical trend, those two gaps need recovered evidence or an isolated validation fixture.

Until those decisions are made, a historical platform score trend cannot be official on any assessment date, because orphaned content, personal sharing, and workload alignment remain insufficient.
