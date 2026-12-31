# Gold evidence sufficiency contract

Contract status: proposed.

## Status values

| Status | Meaning |
| --- | --- |
| Available | Required evidence is present and complete enough for the analytical result |
| Available but incomplete | Some required evidence is present, but coverage is below the analytical completeness rule |
| Insufficient evidence | The result cannot be confirmed because required evidence is missing or incomplete |
| Unavailable | The source or extract required for the result is absent |
| Not applicable | The population or mathematical condition does not apply |
| Observed zero | Evidence is present and the measured value is zero |
| Undefined mathematical result | The calculation is undefined, for example a zero denominator with a positive numerator, or zero creates with positive views |

## Independent numerator and denominator

Gold preserves numerator evidence and denominator evidence independently. A missing denominator is not stored as zero. An observed zero numerator with a positive denominator is an observed zero rate, not missing evidence.

## Propagation

Incomplete source coverage propagates into analytical results as incomplete or insufficient evidence. Gold does not convert missing evidence into zero. Gold does not silently redistribute incomplete KPI weights. Scoring-specific incomplete-assessment behavior remains in scoring.

## Examples

- Capacity hour with `telemetry_observed=false` is missing telemetry, not zero utilization.
- Capacity hour with observed delayed and rejected operations of zero is observed zero throttling.
- Missing lifecycle `created_at` withholds unused status.
- Missing ownership withholds orphan classification.
- Zero creates and positive views leave consumption-to-creation undefined.
- December 15 active-user window is a partial month, not a missing month.

## Scoring consumption in DE-07E

The scoring engine will consume Gold KPI actuals, numerator, denominator, evidence status, and coverage. Existing incomplete-assessment behavior remains unchanged: incomplete assessments do not receive an official score, and possible lower and upper bounds remain scoring outputs. Reusable Gold facts expose evidence status. They do not embed grade caps or weight redistribution.
