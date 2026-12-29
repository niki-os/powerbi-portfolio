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
| FactInventoryItem[Assessment Key] | DimAssessment[Assessment Key] |
| FactInventoryItem[Age Bucket Key] | DimAgeBucket[Age Bucket Key] |
| FactInventoryItem[Usage Classification Key] | DimUsageClassification[Usage Classification Key] |
| FactInventoryItem[Ownership Classification Key] | DimOwnershipClassification[Ownership Classification Key] |
| FactInventoryItem[Item Type Key] | DimItemType[Item Type Key] |
| FactInventoryItem[Assessment Workspace Key] | DimAssessmentWorkspace[Assessment Workspace Key] |
| FactItemOwner[Assessment Key] | DimAssessment[Assessment Key] |
| FactItemOwner[Item Type Key] | DimItemType[Item Type Key] |
| FactItemOwner[Assessment Workspace Key] | DimAssessmentWorkspace[Assessment Workspace Key] |
| FactModelFreshness[Assessment Key] | DimAssessment[Assessment Key] |
| FactModelFreshness[Freshness Classification Key] | DimFreshnessClassification[Freshness Classification Key] |
| FactModelFreshness[Assessment Workspace Key] | DimModelWorkspace[Assessment Workspace Key] |
| FactReportModelBinding[Assessment Key] | DimAssessment[Assessment Key] |
| FactReportModelBinding[Freshness Classification Key] | DimFreshnessClassification[Freshness Classification Key] |
| FactReportModelBinding[Report Assessment Workspace Key] | DimAssessmentWorkspace[Assessment Workspace Key] |
| FactReportModelBinding[Model Assessment Workspace Key] | DimModelWorkspace[Assessment Workspace Key] |

`FactAssessmentKPIScore` and `FactImprovementOpportunity` are not related directly to `DimSubject`. Subject filters reach those facts through `DimKPI`. A direct subject relationship would create an ambiguous path.

`DimAssessmentWorkspace` filters item and report workspace. It relates to `FactInventoryItem`, `FactItemOwner`, and `FactReportModelBinding[Report Assessment Workspace Key]`. `DimModelWorkspace` filters semantic-model workspace. It relates to `FactModelFreshness` and `FactReportModelBinding[Model Assessment Workspace Key]`. Neither workspace role relates to `DimAssessment`. Official score facts do not relate to either role.

KPI actuals and KPI scores share `DimAssessment` and `DimKPI`. They are not joined to each other.

`History Axis` and `Score Donut Segment` are disconnected. Tooltip history measures apply the history key with `TREATAS` after removing `DimAssessment` filters.
