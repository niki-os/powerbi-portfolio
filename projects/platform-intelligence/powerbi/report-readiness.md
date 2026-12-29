# Report readiness

The report pages are not built. The model supports them as follows.

| Page | Tables | Measures | Dimensions |
| --- | --- | --- | --- |
| Platform Scorecard | FactAssessmentPlatform, FactAssessmentSubject, FactCriticalCondition, FactImprovementOpportunity | Official platform and subject scores, trend, coverage, critical counts, leading opportunities, scenario platform score | DimAssessment, DimSubject, DimDate |
| Inventory & Content Hygiene | FactAssessmentKPI, FactAssessmentKPIScore, FactKPIContribution, FactImprovementOpportunity | KPI actual, KPI score, numerator contributions, opportunities | DimAssessment, DimKPI, DimSubject |
| Governance & Security | Same KPI and contribution tables, FactCriticalCondition | Four KPI measures, critical-condition evidence, opportunities | DimAssessment, DimKPI, DimUser, DimWorkspace |
| Semantic Model & Data Health | KPI and contribution tables | Refresh, reuse, and gateway KPI measures and opportunities | DimAssessment, DimKPI, DimSemanticModel, DimGateway |
| Reliability & Operations | KPI tables, FactCriticalCondition, contributions | Incident, availability, throttling, critical evidence | DimAssessment, DimKPI, DimGateway, DimCapacity |
| Usage & Adoption Effectiveness | KPI tables and contributions | Active users, endorsement, consumption, concentration | DimAssessment, DimKPI |
| FinOps & Capacity Management | KPI tables and contributions | Cost, unused capacity, utilization, workload alignment | DimAssessment, DimKPI, DimCapacity |

`KPI Display Status` distinguishes no-creation consumption from a scored ratio. Missing actuals stay blank.
