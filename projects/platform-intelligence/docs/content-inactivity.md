# Content inactivity

Unused definition version: `kinfield-unused-2`. Previous definition: `kinfield-unused-1`, which treated only `ViewReport` as qualifying usage.

## Date convention

Ages use the UTC calendar date of the stored timestamp (`value[:10]`) and the assessment date. Today's date is never used. Timestamp values are retained so threshold comparisons can use the original event time.

Inactivity Age Days = Assessment Date − Last Qualifying Consumption Date, when that last date is exact.

## Evidence classifications

| Classification | Meaning |
| --- | --- |
| `exact` | A qualifying consumption event is known, and activity evidence is complete from that event date through the assessment date |
| `never_consumed` | No qualifying consumption exists, and activity evidence is complete from item creation through the assessment date. Exact inactivity then uses the creation date |
| `bounded` | Complete trailing coverage establishes a minimum inactivity duration, but not an exact last consumption date |
| `insufficient_evidence` | Coverage gaps prevent an exact age or a defensible minimum |
| `unknown` | Creation or activity evidence is missing |

Creation date is a fallback only for confirmed never-consumed items. Incomplete retention is not treated as lifetime inactivity.

A known historical consumption event does not establish the exact last consumption date if later activity evidence is incomplete.

## Displayed classifications

Each item receives one displayed classification.

Exact buckets:

| Classification | Inclusive days | Sort |
| --- | --- | --- |
| ≤30 days | 0–30 | 1 |
| 31–60 days | 31–60 | 2 |
| 61–90 days | 61–90 | 3 |
| 91–180 days | 91–180 | 4 |
| 181–365 days | 181–365 | 5 |
| >365 days | 366 or more | 6 |

Evidence-aware classifications:

| Classification | Rule | Sort |
| --- | --- | --- |
| At least 90 days | Bounded minimum is 90–179 | 7 |
| At least 180 days | Bounded minimum is 180–365 | 8 |
| Unknown | Exact bucket is not established and the minimum is below 90, or evidence is insufficient | 9 |

If a bounded minimum is at least 366 days, the exact `>365 days` bucket is established unambiguously and is used.

Exact and bounded assignments do not overlap.

## Official unused-content KPI

The 90-day window, minimum item age of 90 days, shared-workspace eligibility, supported content scope, evidence coverage, scoring curves, weights, and grade boundaries are unchanged.

An eligible item is unused when complete window evidence shows no qualifying consumption. Refresh, edit, publish, and administrative operations do not prevent unused classification.

The official binary unused classification remains distinct from exact or bounded inactivity duration and from the broader inventory population.

## KPIs reserved for later review

These approved KPIs still use `ViewReport` only:

- Active monthly users
- Endorsed content consumption
- Consumption-to-creation ratio
- Concentration of attention
- Cost per active user, through the active-user denominator

They can later reuse `kinfield-activity-ops-1` if a definition change is approved.
