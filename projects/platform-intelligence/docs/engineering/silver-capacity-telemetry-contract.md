# Silver capacity telemetry contract

## Preserved measurements

Capacity identity, SKU, provisioned minutes, observation interval, derived duration in seconds, source utilization percentage, utilization unit, interactive and background operation counts, eligible/delayed/rejected/normal counts, telemetry presence, throttling classification, measurement origin, completeness, and provenance.

`observation_duration_seconds = provisioned_minutes * 60` when provisioned minutes are supplied.

CU-seconds are stored only when the source supplies them. Historical and integration sources did not supply CU-seconds, so those columns remain null.

## Distinct conditions

| Condition | Evidence |
| --- | --- |
| Observed zero utilization | `telemetry_observed=true`, `utilization_pct=0`, completeness complete |
| Observed zero throttling | `telemetry_observed=true`, `delayed_operations=0` |
| Missing telemetry | `telemetry_observed=false`, utilization and counts null, completeness missing |

Observed zero delayed operations is not observed zero utilization. Observed zero utilization is not missing telemetry. Missing telemetry is not idle capacity.

## Historical results

- 24,480 capacity observations
- 1 missing telemetry observation
- 0 observed zero-utilization hours
- CU-seconds not fabricated

## Downstream readiness

Silver can supply standardized evidence for throttling rate, utilization efficiency, unused capacity cost, expenditure analysis, historical placement, and workload-to-license alignment. Those KPI calculations were not implemented. No idle, healthy, saturated, headroom, or scoring thresholds were applied.
