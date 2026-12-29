# Evidence coverage

This review uses the refined Kinfield Bronze history after activity recovery. It does not calculate scores.

## Why the evidence was refined

`kinfield-evidence-1` left every assessment incomplete because ownership, personal-permission, and license extracts were missing on every date, and because August activity, November gateway intervals, and December endorsement history were incomplete. `kinfield-evidence-2` fills those canonical gaps from original fictional evidence. `kinfield-evidence-3` keeps that coverage and spreads content creation dates across a longer lifecycle. `kinfield-evidence-4` keeps those creation dates and adds consumption, maintenance, authoring, and administrative activity needed for inactivity analysis. Missing-evidence cases remain in validation fixtures.

## Assessment completeness

A complete assessment has an official actual, or a genuine not-applicable result, for every applicable KPI, and enough evidence to evaluate the four critical conditions. Scores are not calculated.

| Assessment | Version | Official KPIs | Insufficient | Unavailable | Status | Remaining gap |
| --- | --- | --- | --- | --- | --- | --- |
| 30 Jun | `kinfield-assessment-1` | 22 | 0 | 0 | Complete | None |
| 31 Jul | `kinfield-assessment-1` | 22 | 0 | 0 | Complete | None |
| 31 Aug | `kinfield-assessment-1` | 13 | 8 | 0 | Incomplete | 15 Aug activity was not yet available. The 31 Aug excess-access extract is missing. Elevated access is observed but not officially eligible. |
| 31 Aug | `kinfield-assessment-1-restated` | 19 | 2 | 0 | Incomplete | Recovered activity is available. The access gap is still unresolved. Elevated access remains observed but not officially eligible. |
| 30 Sep | `kinfield-assessment-1` | 22 | 0 | 0 | Complete | None |
| 31 Oct | `kinfield-assessment-1` | 22 | 0 | 0 | Complete | None |
| 30 Nov | `kinfield-assessment-1` | 22 | 0 | 0 | Complete | None |
| 15 Dec | `kinfield-assessment-1` | 22 | 0 | 0 | Complete | None |

No KPI was not applicable on these dates.

The earlier 26A.1 coverage counts of 13 official plus 8 insufficient, and 19 official plus 2 insufficient, omitted the remaining KPI. Gold contains exactly 22 records for every assessment version. On both August versions, `elevated_access_sprawl` is `available` with an observed actual, and `official_eligible` is false because one workspace lacks access evidence. That is a reporting omission, not an analytical defect. Scoring withholds that observed actual.

## Original August assessment

The original 31 Aug cutoff is `2026-09-01T00:00:00Z`. Recovered 15 Aug activity becomes available at `2026-09-10T00:00:00Z`, so the original assessment still treats that day as missing. Unused content, active users, endorsed consumption, consumption-to-creation, concentration, and cost per active user stay insufficient. The missing excess-access extract makes non-compliant workspace and workload alignment insufficient. Elevated access is observed, and the official actual is withheld because one workspace lacks access evidence.

The restated assessment uses cutoff `2026-09-16T00:00:00Z`. It can use recovered activity. It does not overwrite the original assessment. The access gap still withholds non-compliant workspace, elevated access, and workload alignment.

## Time fields

| Field | Meaning in this demonstration |
| --- | --- |
| Event time | `CreationTime` on the activity row. Recovered 15 Aug events keep their original timestamps. |
| Observation time | Snapshot date or activity window end requested by the replay. |
| Extraction time | Simulator clock. Historical replay uses 16 Dec 2026. Recovery uses 10 Sep 2026. |
| Evidence availability | Date the observation can be used. Ordinary days are available at the end of the observation day. Recovered 15 Aug activity is available on 10 Sep. |
| Assessment cutoff | Last instant of evidence the assessment version may use. |
| Restatement time | Publication time of `kinfield-assessment-1-restated`, 16 Sep 2026. |

These timestamps are simulated. They are not the wall-clock time of a later local run.

## Remaining intentional gaps

- Canonical 15 Aug activity is absent from the original extract set. The recovered file is ingested later.
- The 31 Aug excess-access extract remains missing.
- Validation fixtures still cover missing activity, ownership, permissions, licenses, endorsement history, unknown endorsement, truncated refresh history, missing gateway observations, missing capacity telemetry, invalid operations, zero denominators, lifecycle boundaries, and expired exceptions.

## Official-actual eligibility

Missing activity is not zero usage. Missing ownership is not orphaned content. An empty permission observation is observed absence. A missing permission record is not. An empty license-details response is unlicensed. A missing license extract is not. Missing gateway minutes are not available time.
