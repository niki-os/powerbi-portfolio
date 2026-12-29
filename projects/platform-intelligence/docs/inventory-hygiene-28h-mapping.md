# Prompt 28H field and measure mapping

These objects are ready for visual authoring after Prompt 28G.2. Do not bind official score measures to diagnostic filters. Diagnostic visuals are not implemented in this correction.

## Content Inactivity Distribution

Title: Content Inactivity Distribution

Rows: Item Type

Columns: Inactivity Age Bucket or evidence-aware inactivity classification

Values: Distinct item count as a percentage of grand total

| Role | Object |
| --- | --- |
| Row field | `DimItemType[Item Type]` |
| Column field | `DimInactivityClassification[Inactivity Classification]` |
| Column sort | `DimInactivityClassification[Inactivity Classification Sort]` |
| Value measure | `[Inventory Item Count % of Grand Total]` |
| Supporting count | `[Inventory Item Count]` |
| Usage classification filter | `DimUsageClassification[Usage Classification]` |
| Evidence classification | `FactInventoryItem[Inactivity Evidence Classification]` |
| Never-consumed indicator | `FactInventoryItem[Never Consumed]` |
| Exact inactivity age | `FactInventoryItem[Exact Inactivity Age Days]` |
| Minimum confirmed inactivity age | `FactInventoryItem[Minimum Confirmed Inactivity Age Days]` |
| Last qualifying consumption | `FactInventoryItem[Last Qualifying Consumption At]` |
| Last maintenance activity | `FactInventoryItem[Last Maintenance Activity At]` |
| Creation age, retained for lifecycle analysis | `FactInventoryItem[Item Age Days]` and `DimAgeBucket[Age Bucket]` |
| Inventory eligibility filters | `FactInventoryItem[Unused KPI In Scope]`, `FactInventoryItem[Unused KPI Eligible]`, `FactInventoryItem[Lifecycle Status]` |
| Item or report workspace filter | `DimAssessmentWorkspace[Workspace]` |

Support two populations:

- All inventory: no usage-classification filter.
- Eligible unused: `DimUsageClassification[Usage Classification]` = Eligible and unused.

`[Inventory Item Count % of Grand Total]` removes item-type, creation-age, and inactivity-classification filters from the denominator. It keeps the usage-classification filter, so the unused population percentage is of unused items.

Creation age is not the matrix grouping.

December all-inventory inactivity matrix from Gold against `kinfield-evidence-4`:

| Item type | ≤30 days | 31–60 days | 61–90 days | 91–180 days | 181–365 days | At least 180 days | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Report | 30 | 5 | 2 | 2 | 2 | 5 | 46 |
| Semantic model | 18 | 0 | 2 | 1 | 0 | 7 | 28 |
| Grand total | 48 (64.9%) | 5 (6.8%) | 4 (5.4%) | 3 (4.1%) | 2 (2.7%) | 12 (16.2%) | 74 (100%) |

The retained activity window starts on 1 April 2026. Exact `>365 days` inactivity cannot be established from that window. Items with no observed consumption and incomplete lifetime evidence appear as `At least 180 days`. `At least 90 days`, `>365 days`, and `Unknown` remain available classifications.

December unused-eligible inactivity matrix:

| Item type | 91–180 days | 181–365 days | At least 180 days | Total |
| --- | ---: | ---: | ---: | ---: |
| Report | 1 | 2 | 2 | 5 |
| Semantic model | 1 | 0 | 7 | 8 |
| Grand total | 2 | 2 | 9 | 13 |

## Stale-content table

| Role | Object |
| --- | --- |
| Report name | `FactReportModelBinding[Report Name]` |
| Report workspace name | `FactReportModelBinding[Workspace Name]` |
| Semantic model name | `FactReportModelBinding[Semantic Model]` |
| Model workspace name | `FactReportModelBinding[Model Workspace Name]` |
| Last successful refresh date | `FactReportModelBinding[Last Successful Refresh Date]` |
| Days since last successful refresh | `FactReportModelBinding[Days Since Last Successful Refresh]` |
| Stale classification filter | `DimFreshnessClassification[Freshness Classification]` = Stale, or `FactReportModelBinding[Stale Status]` |
| Applicable freshness threshold | `FactReportModelBinding[Max Age Hours]` and `FactReportModelBinding[Freshness Class]` |
| Evidence status | `FactReportModelBinding[Refresh Evidence Status]` and `FactReportModelBinding[Binding Evidence Status]` |
| Report workspace filter | `DimAssessmentWorkspace[Workspace]` |
| Model workspace filter | `DimModelWorkspace[Workspace]` |
| Default sorting field | `FactReportModelBinding[Days Since Last Successful Refresh]` descending, then `FactReportModelBinding[Report Name]` |

Report counts must not be used as the stale-content KPI numerator. Unbound models have a blank report workspace and remain visible under a model-workspace filter.

## Orphaned-content table

| Role | Object |
| --- | --- |
| Item name | `FactInventoryItem[Item Name]` |
| Item type | `DimItemType[Item Type]` or `FactInventoryItem[Item Type]` |
| Workspace name | `FactInventoryItem[Workspace Name]` |
| Official orphan classification filter | `FactInventoryItem[Official Orphan]` or `FactInventoryItem[Orphan Classification]` |
| No-active-employee-owner indicator | `FactInventoryItem[No Active Employee Owner]` |
| Ownership classification | `DimOwnershipClassification[Ownership Classification]` |
| Orphan reason | `FactInventoryItem[Orphan Reason]` |
| Evidence status | `FactInventoryItem[Ownership Evidence Status]` |
| Item workspace filter | `DimAssessmentWorkspace[Workspace]` |

## Remaining 28H decisions

- Default inactivity-matrix population.
- Whether the stale table shows only stale models or also fresh and insufficient-evidence rows.
- Whether the orphaned table uses official orphans or items without an active employee owner.
