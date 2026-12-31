# Gold capacity evidence assessment

Investigation date: 31 December 2026.

## Existing KPI requirements versus future intelligence

Existing contracts:

- Capacity throttling rate: delayed plus rejected operations divided by eligible operations. Observed hours must be at least 90 percent of recorded hours.
- Capacity utilization efficiency: healthy provisioned minutes divided by observed provisioned minutes. Healthy is 40 through 80 percent inclusive. Observed provisioned time must be at least 90 percent.
- Unused capacity cost: estimated unused cost divided by capacity expenditure, after 30 percent headroom. Unobserved provisioned time must be at most 10 percent. The estimate is not recoverable savings.
- Cost per active user: demonstration expenditure divided by active monthly users.

These KPIs are percentage, operation-count, duration, and expenditure based. CU-seconds are a desirable future capacity-intelligence capability. They are not required to reproduce the existing KPI definitions.

## Actual historical measurements

| Measurement | Result |
| --- | --- |
| Capacity hours | 24,480 |
| Observed telemetry hours | 24,479 |
| Missing telemetry hours | 1 |
| Observed zero utilization hours | 0 |
| Observed zero throttling hours | 24,358 |
| Throttled hours | 121 |
| CU-seconds present | 0 |
| Provisioned minutes present | 24,480 |
| Observation duration present | 24,480 |
| Workspace capacity assignments | 2,112 |

Missing telemetry example: capacity `ab394946-6710-5e44-bbec-2624233598c2`, interval `2026-06-01 20:00:00-04`, `telemetry_observed=false`, `utilization_pct=null`, `delayed_operations=null`, `completeness_status=missing`.

Zero throttling is observed. Missing telemetry remains distinct from zero. CU-seconds remain unavailable and were not fabricated.

## Expenditure

Bronze capacity expenditure contains `period_start`, `period_end`, and amount. Silver v2 `capacity_expenditure` currently retains `period_start` and drops `period_end`. License expenditure has the same defect. Existing cost KPIs match both period start and period end. Targeted Silver correction is required for `period_end`.

December capacity expenditure in Silver v2 is 845.00 demonstration dollars across 3 capacity rows. That matches the December 15 legacy unused-capacity-cost denominator.

## Headroom, classifications, and unused cost

Preserve:

- Idle utilization below 40 percent
- Healthy utilization 40 through 80 inclusive
- 30 percent headroom allowance
- Estimated unused expenditure distinct from recoverable financial savings
- Historical capacity assignment
- Observation duration and provisioned capacity

## Sufficiency conclusion

Existing percentage-based utilization, throttling, and expenditure measurements are sufficient to reproduce the approved capacity KPIs, provided `period_end` is restored on expenditure tables. CU-seconds are not required for those KPIs and must not be invented. Missing telemetry must not be converted to zero utilization or zero throttling.
