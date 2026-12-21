# Scoring methodology

Scoring reads independently validated Gold KPI actuals and `kinfield-score-1`. It does not recalculate source-level actuals and does not change Bronze or Silver evidence.

```text
Bronze -> Silver -> Gold KPI actuals -> versioned scoring configuration -> scoring engine -> historical assessment facts
```

All thresholds are illustrative demonstration policy. They are not Microsoft recommendations or industry benchmarks.

## Hierarchy

Six subjects have equal relative weight `1`. Each subject therefore contributes exactly one-sixth of the uncapped platform score. KPIs inside a subject also have equal relative weight `1`. A three-KPI subject uses `1/3`. A four-KPI subject uses `1/4`. Rounded percentages are display values only.

## Curves

Ratio actuals are fractions. A Gold actual of `0.10` means 10 percent. Curve points use the same fractions. Scores stay between 0 and 100. Intermediate scores are not rounded. Display rounding happens after grade determination.

Piecewise linear interpolation clamps outside the outer points, except workload-to-license alignment, which scores 0 below 70 percent and 40 at exactly 70 percent.

| KPI | Direction | Curve |
| --- | --- | --- |
| Unused content rate | Lower is better | 10% = 100, 30% = 60, 50% and above = 0 |
| Stale-content rate | Lower is better | 5% = 100, 15% = 60, 30% and above = 0 |
| Orphaned content rate | Lower is better | 0% = 100, 5% = 50, 15% and above = 0 |
| Individual access policy violation rate | Lower is better | 0% = 100, 10% = 60, 25% and above = 0 |
| Personal workspace sharing rate | Lower is better | 0% = 100, 10% = 50, 25% and above = 0 |
| Non-compliant workspace rate | Lower is better | 0% = 100, 10% = 50, 20% and above = 0 |
| Elevated access sprawl | Lower is better | 0% = 100, 10% = 50, 20% and above = 0 |
| Refresh failure rate | Lower is better | 2% = 100, 10% = 60, 25% and above = 0 |
| Long-running refresh rate | Lower is better | 5% = 100, 20% = 60, 40% and above = 0 |
| Model reuse rate | Higher is better | 0% = 0, 25% = 60, 50% and above = 100 |
| Gateway dependency rate | Lower is better | 5% = 100, 20% = 60, 40% and above = 0 |
| Incident frequency | Lower is better | 0 = 100, 2 = 60, 5 and above = 0. December prorates the count points by 15/31. |
| Gateway availability | Higher is better | 97% and below = 0, 99% = 80, 99.5% and above = 100 |
| Capacity throttling rate | Lower is better | 1% = 100, 5% = 60, 15% and above = 0 |
| Active monthly users | Higher is better | Count divided by the applicable target. 0 = 0, 0.70 = 60, 1 and above = 100. Full-month target is 12. |
| Endorsed content consumption | Higher is better | 0% = 0, 25% = 60, 50% and above = 100 |
| Consumption-to-creation ratio | Higher is better | 5 = 0, 15 and above = 100. No upper penalty. |
| Concentration of attention | Target range | 20% = 0, 40% through 75% = 100, 95% = 0 |
| Cost per active user | Lower is better | 40 demonstration dollars or below = 100, 80 = 60, 120 and above = 0 |
| Unused capacity cost | Lower is better | Estimated unused-cost fraction: 10% = 100, 25% = 60, 50% and above = 0 |
| Capacity utilization efficiency | Higher is better | 20% and below = 0, 50% = 60, 80% and above = 100 |
| Workload-to-license alignment | Higher is better | Below 70% = 0, 70% = 40, 90% = 80, 100% = 100 |

## Special cases

Active monthly users keep the raw count, the full-month target, the applicable target, and attainment. December uses `12 × 15/31`.

When creation is positive, consumption-to-creation uses the higher-is-better curve. When consumption is positive and creation is zero, the ratio stays undefined, the display status is `No creation`, and views are scored against 50 for a full month, prorated on 15 December. Meeting that target scores 100. Both counts zero is not applicable.

Unused capacity cost scores the estimated unused-cost percentage. Demonstration dollars stay beside the score. The estimate is not recoverable savings.

## Eligibility

An observed actual is scored only when the analytical contract marks it officially eligible. Available but withheld actuals, insufficient evidence, and unavailable evidence receive no score. Missing evidence is not scored as zero. A legitimate poor result may score zero.

Not-applicable KPIs leave the subject denominator and their weight is redistributed. Insufficient or unavailable KPIs keep their weight and withhold the official subject score.

## Grades and caps

A is 90 through 100. B is 80 up to 90. C is 70 up to 80. D is 60 up to 70. F is below 60. The grade uses the unrounded official platform score. Incomplete assessments have no grade.

The four critical conditions each cap the official score at 79. The lowest applicable cap wins. A score already below the cap is not raised. Caps do not change KPI or subject scores.

## Incomplete bounds

Unresolved applicable contributions use 0 for the lower bound and 100 for the upper bound. Known scores stay fixed. These bounds are possible scores, not an official result and not a confidence interval.

## Improvement opportunities

Each scored KPI has an independent scenario that moves it to its configured target. The report can compare uncapped platform gain with official gain after current confirmed caps. KPI improvement does not clear a critical condition. Critical-condition remediation is a separate scenario. Independent scenarios are not summed.
