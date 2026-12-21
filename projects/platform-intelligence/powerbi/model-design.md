# Semantic model design

Import model. Automatic date/time is off. `DimDate` is the date table and covers 1 April 2026 through 15 December 2026.

## Tables

| Table | Grain | Rows |
| --- | --- | ---: |
| DimDate | One calendar date | 259 |
| DimAssessment | One assessment version | 8 |
| DimSubject | One administration subject | 6 |
| DimKPI | One approved KPI | 22 |
| DimWorkspace | One workspace | 24 |
| DimContent | One report | 48 |
| DimSemanticModel | One semantic model | 28 |
| DimUser | One user | 18 |
| DimCapacity | One capacity | 4 |
| DimGateway | One gateway | 2 |
| DimCriticalCondition | One critical-condition definition | 4 |
| DimScoringCurve | One scoring curve, including the December incident curve | 24 |
| DimGradeBoundary | One letter-grade band | 5 |
| DimSubjectWeight | One official subject weight | 6 |
| DimKPIWeight | One official KPI weight | 22 |
| FactScoringCurvePoint | One curve point | 71 |
| FactAssessmentKPI | Assessment version and KPI actual | 176 |
| FactAssessmentKPIScore | Assessment version and KPI score | 176 |
| FactAssessmentSubject | Assessment version and subject | 48 |
| FactAssessmentPlatform | Assessment version | 8 |
| FactCriticalCondition | Assessment version and condition | 32 |
| FactImprovementOpportunity | One stored independent opportunity | 171 |
| FactKPIContribution | Assessment, KPI, and contributing entity | 24,352 |

Operational event facts such as activity, refresh, capacity hours, and gateway intervals are not imported. Diagnostics use `FactKPIContribution` and the entity dimensions.

## Assessment selection

`Assessment Key` is `assessment date|assessment version`. Original and restated August are separate rows.

Default trend rule: for each assessment date, use the restated version when one exists; otherwise use the original version. That keeps August from being counted twice. Users can still select both August versions.

Latest official assessment is derived from `Is Latest Official`, not from `TODAY()`. The demonstration is fixed at 15 December 2026.

## Disconnected tables

Scenario weight, input, policy, remediation, and subject tables have no relationships. They affect scenario measures only.

`FactKPIContribution` is related to assessment and KPI only. Entity names are stored on the contribution rows so a diagnostic selection does not filter official scores.

Grade, weight, and curve-definition tables used only by scenario measures are otherwise disconnected, except curve points relate to `DimScoringCurve`.

## Field parameters and calculation groups

Neither is used. KPI actuals, scores, and scenario results are separate measures, which keeps official and hypothetical values distinct without calculation-group precedence.
