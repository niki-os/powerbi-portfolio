# Gold inactivity evidence reconciliation

Contract status: implemented in DE-07B.1. Official unused-content eligibility remains subject to the approved 90-day age and complete 90-day coverage requirement.

## Distinct questions

Exact inactivity requires a known inactivity reference and sufficient qualifying consumption evidence from that reference through the assessment boundary.

Official unused-content eligibility requires the existing approved minimum content age, activity coverage, historical eligibility, and evidence sufficiency rules.

A coverage gap before a known latest consumption event does not automatically prevent exact inactivity. A coverage gap after that event prevents unsupported exact inactivity. A lower bound is not represented as exact. First observed existence is not substituted for creation time. Never-observed consumption uses creation time as an exact inactivity reference only when complete eligible lifetime coverage supports that conclusion.

## Reported August example

Report `075a6404-e6d9-559f-97bf-18eee5aba81d` last qualifying consumption is `2026-08-31 08:55:00Z`.

Original August:

- inactivity classification: exact
- inactivity days: 0
- coverage after consumption: complete
- complete 90-day coverage: false
- unused KPI eligible: false
- reason: `incomplete_activity_window`

Restated August recovers the 90-day activity window. Exact inactivity remains 0 days, and unused KPI eligibility becomes true because qualifying consumption occurred in the window.

The August activity recovery does not restore the missing August 31 access extract.

## Historical diagnostic changes

Starting DE-07B inactivity classes: exact 384, unknown 63, bounded 23.

Corrected DE-07B.1 inactivity classes: exact 318, unknown 141, bounded 11.

Classification changes: 136 rows.

- exact to unknown: 93
- unknown to exact: 15
- bounded to exact: 20
- exact to bounded: 8

Unused KPI eligibility changes: 0.

The exact-to-unknown rows are items with no qualifying consumption whose lifetime coverage from creation is incomplete. Example: report `f1454cb6-6394-5eaa-b639-e71df2ebfbdf` on 30 June 2026 remains unused-KPI eligible because 90-day coverage is complete, while exact inactivity is unknown because coverage from `2026-03-31` is incomplete.

These diagnostic changes do not change official candidate unused-content results.
