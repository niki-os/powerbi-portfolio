# Data dictionary

Analytical outputs are written under the runtime analytics directory. They are not committed.

## Silver

| Table | Grain |
| --- | --- |
| workspace_snapshot | Workspace and snapshot date |
| report_snapshot | Report and snapshot date |
| model_snapshot | Semantic model and snapshot date |
| fabric_workspace_snapshot | Fabric workspace and snapshot date |
| fabric_item_snapshot | Fabric item and snapshot date |
| capacity_snapshot | Capacity and snapshot date |
| gateway_snapshot | Gateway and snapshot date |
| user_snapshot | User and snapshot date |
| license_detail | User, snapshot date, and SKU |
| access_assignment | Workspace or item principal and snapshot date |
| activity_event | Activity event id |
| activity_coverage_day | Activity date, covered flag, availability timestamp, and recovery flag |
| refresh_attempt | Model and refresh request id |
| ownership | Ownership row |
| item_permission | Item permission row |
| content_lifecycle | Content lifecycle row |
| capacity_hour | Capacity and hour |
| gateway_interval | Gateway and interval |
| incident | Incident id |
| ingestion_execution | Bronze run |

Timestamps are stored as source UTC strings. Snapshot dates are the observation date.

## Gold

| Table | Grain |
| --- | --- |
| DimAssessment | Assessment date and version |
| DimDate | Calendar date from 1 Apr 2026 through 15 Dec 2026 |
| DimKPI | KPI id |
| DimSubject | Subject id |
| DimOrganization | Demonstration organization |
| DimWorkspace, DimContent, DimSemanticModel, DimCapacity, DimGateway, DimUser | Entity identity on 15 Dec 2026 |
| BridgeReportModel | Report-to-model binding and snapshot date |
| BridgeWorkspaceCapacity | Workspace capacity assignment and snapshot date |
| FactAssessmentKPI | Assessment date, version, and KPI |
| FactContentLifecycle | Content lifecycle row |
| FactKPIContribution | Assessment date, KPI, and contributing entity |
| FactEvidenceCoverage | Assessment date and KPI |
| FactActivity, FactRefresh, FactCapacityPerformance, FactGatewayAvailability, FactIncident | Source event or observation |
| FactInventoryItem | Assessment version and content item |
| FactItemOwner | Assessment version, item, and current owner observation |
| FactModelFreshness | Assessment version and semantic model |
| FactReportModelBinding | Assessment version and report, plus unbound models |
| DimAssessmentWorkspace | Assessment version and item or report workspace |
| DimModelWorkspace | Assessment version and semantic-model workspace |
| DimAgeBucket, DimUsageClassification, DimOwnershipClassification, DimFreshnessClassification, DimItemType | Diagnostic classification |

`FactAssessmentKPI` stores actual, unit, numerator, denominator, populations, coverage, evidence status, official eligibility, policy version, and explanation. Scores live on `FactAssessmentKPIScore` so the independently validated actuals stay unchanged.

## Scoring tables

| Table | Grain |
| --- | --- |
| FactAssessmentKPIScore | Assessment date, assessment version, KPI, and scoring configuration |
| FactAssessmentSubject | Assessment date, assessment version, subject, and scoring configuration |
| FactAssessmentPlatform | Assessment date, assessment version, and scoring configuration |
| FactCriticalCondition | Assessment date, assessment version, condition, and scoring configuration |
| FactImprovementOpportunity | One independent KPI or critical-condition scenario |
| DimScoringConfiguration | Scoring configuration identifier |
| DimScoringCurve | Curve identifier and configuration |
| FactScoringCurvePoint | Curve identifier, point order, and configuration |
| DimSubjectWeight | Subject and configuration |
| DimKPIWeight | KPI and configuration |
| DimGradeBoundary | Grade and configuration |
| DimCriticalCondition | Condition and configuration |

Nullable official scores mean the assessment is incomplete. Possible-score bounds are not official scores.

## Power BI export

`powerbi/export_gold.py` writes the semantic-model CSV files under `sample-data/`. Assessment keys combine assessment date and assessment version. Empty numeric fields stay empty so missing actuals and incomplete official scores remain blank. The export adds the December incident curve `incident_frequency_partial` from the scoring configuration. It does not change Gold scoring results.
