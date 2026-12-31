# Gold scoring interface design

Contract status: proposed. Scoring is not redesigned or implemented in DE-07A.

## Preserved scoring behavior

- Six equally weighted subjects
- Existing KPI weights
- Existing scoring curves
- Existing grade thresholds
- Existing critical-condition caps
- Existing incomplete-assessment behavior
- Existing improvement-opportunity semantics
- Official versus what-if separation

Official December 15 platform score remains `71.64272297979521`.

## Current inputs

Scoring currently reads Gold `FactAssessmentKPI`, `FactKPIContribution`, and `DimAssessment`, then reads legacy Silver for critical conditions.

## Proposed stable interface

Scoring consumes:

- `gold_assessment_context`
- `fact_assessment_kpi`
- `fact_kpi_contribution`
- `fact_assessment_evidence_coverage`
- `fact_evidence_sufficiency`

Critical-condition evaluation in DE-07E should consume Gold analytical facts rather than legacy Silver:

- incidents
- capacity hours
- gateway intervals
- workspace access
- approved external administrators
- principal account state as currently used by the existing condition, without treating account state as employment

Reusable analytical facts do not contain scores, grades, weights, or caps.

## What-if separation

Official scoring continues to use `kinfield-score-1`. Alternative configurations remain isolated. Gold analytical results are configuration-independent.

## DE-07E boundary

DE-07E integrates scoring with Gold results. DE-07A only designs the interface.
