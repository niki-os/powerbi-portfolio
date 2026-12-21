# Relationship catalog

All relationships are one-to-many and single direction.

| From | To |
| --- | --- |
| DimAssessment[Assessment Date] | DimDate[Date] |
| FactAssessmentKPI[Assessment Key] | DimAssessment[Assessment Key] |
| FactAssessmentKPI[KPI Key] | DimKPI[KPI Key] |
| FactAssessmentKPIScore[Assessment Key] | DimAssessment[Assessment Key] |
| FactAssessmentKPIScore[KPI Key] | DimKPI[KPI Key] |
| FactAssessmentSubject[Assessment Key] | DimAssessment[Assessment Key] |
| FactAssessmentSubject[Subject Key] | DimSubject[Subject Key] |
| FactAssessmentPlatform[Assessment Key] | DimAssessment[Assessment Key] |
| FactCriticalCondition[Assessment Key] | DimAssessment[Assessment Key] |
| FactCriticalCondition[Condition Key] | DimCriticalCondition[Condition Key] |
| FactImprovementOpportunity[Assessment Key] | DimAssessment[Assessment Key] |
| FactImprovementOpportunity[KPI Key] | DimKPI[KPI Key] |
| FactImprovementOpportunity[Condition Key] | DimCriticalCondition[Condition Key] |
| FactKPIContribution[Assessment Key] | DimAssessment[Assessment Key] |
| FactKPIContribution[KPI Key] | DimKPI[KPI Key] |
| DimKPI[Subject Key] | DimSubject[Subject Key] |
| FactScoringCurvePoint[Curve Id] | DimScoringCurve[Curve Id] |

`FactAssessmentKPIScore` and `FactImprovementOpportunity` are not related directly to `DimSubject`. Subject filters reach those facts through `DimKPI`. A direct subject relationship would create an ambiguous path.

KPI actuals and KPI scores share `DimAssessment` and `DimKPI`. They are not joined to each other.
