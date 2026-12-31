# Gold historical assessment architecture

Contract status: proposed.

## Approved assessment identities

| Assessment Key | Assessment date | Version | Evidence cutoff | Period | Restated |
| --- | --- | --- | --- | --- | --- |
| 2026-06-30\|kinfield-assessment-1 | 2026-06-30 | kinfield-assessment-1 | 2026-07-01T00:00:00Z | June 2026 | No |
| 2026-07-31\|kinfield-assessment-1 | 2026-07-31 | kinfield-assessment-1 | 2026-08-01T00:00:00Z | July 2026 | No |
| 2026-08-31\|kinfield-assessment-1 | 2026-08-31 | kinfield-assessment-1 | 2026-09-01T00:00:00Z | August 2026 | No |
| 2026-08-31\|kinfield-assessment-1-restated | 2026-08-31 | kinfield-assessment-1-restated | 2026-09-16T00:00:00Z | August 2026 | Yes |
| 2026-09-30\|kinfield-assessment-1 | 2026-09-30 | kinfield-assessment-1 | 2026-10-01T00:00:00Z | September 2026 | No |
| 2026-10-31\|kinfield-assessment-1 | 2026-10-31 | kinfield-assessment-1 | 2026-11-01T00:00:00Z | October 2026 | No |
| 2026-11-30\|kinfield-assessment-1 | 2026-11-30 | kinfield-assessment-1 | 2026-12-01T00:00:00Z | November 2026 | No |
| 2026-12-15\|kinfield-assessment-1 | 2026-12-15 | kinfield-assessment-1 | 2026-12-16T00:00:00Z | December 2026 month to date | No |

Evidence baseline remains `kinfield-evidence-4`. Policy version remains `kinfield-policy-1`. Unused definition remains `kinfield-unused-2`. Activity taxonomy remains `kinfield-activity-ops-1`.

## Distinctions Gold must preserve

- Assessment period: the business measurement window, for example 1 August through 31 August.
- Assessment date: the as-of date.
- Evidence cutoff: the latest evidence-availability time eligible for that assessment.
- Evidence baseline: `kinfield-evidence-4`.
- Business rule version: unused definition, taxonomy, policy, and KPI contract versions.
- Analytical contract version: proposed `gold-contract-0` until owner approval.
- Restatement identity: original versus restated August.
- Transformation execution identity: Gold run identifier.

## Current-state leakage controls

A later evidence cutoff must not automatically expand the business measurement period. The restated August assessment may include recovered 15 August activity that became available by 16 September. It must not include September business activity.

As-of dimensions must be filtered to the assessment date and cutoff. Last-snapshot 15 December names must not be joined to June facts.

## Original and restated coexistence

Original and restated August share an assessment date and differ by assessment version, cutoff, publication time, restatement reason, and supersedes. Gold stores both under distinct `assessment_key` values. Restatement does not overwrite the original rows.

Default trend consumers may prefer the restated August version. Official identity remains the assessment key.

## Partial month

December 15 is a partial month. Observation start is 1 December and observation end is 15 December. Incident frequency remains a raw count. Scoring, not Gold reusable facts, owns December incident proration.
