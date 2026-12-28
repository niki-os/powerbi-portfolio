# Prompt 28H field and measure mapping

These objects are ready for visual authoring. Do not bind official score measures to diagnostic filters.

## Unused content matrix

| Role | Object |
| --- | --- |
| Row field | `DimItemType[Item Type]` |
| Column field | `DimAgeBucket[Age Bucket]` |
| Column sort | `DimAgeBucket[Age Bucket Sort]` |
| Value measure | `[Inventory Item Count % of Grand Total]` |
| Supporting count | `[Inventory Item Count]` |
| Usage classification filter | `DimUsageClassification[Usage Classification]` |
| Evidence status filter | `FactInventoryItem[Evidence Completeness]` or `FactInventoryItem[Activity Window Complete]` |
| Inventory eligibility filters | `FactInventoryItem[Unused KPI In Scope]`, `FactInventoryItem[Unused KPI Eligible]`, `FactInventoryItem[Lifecycle Status]` |
| Item or report workspace filter | `DimAssessmentWorkspace[Workspace]` |

Default population is not hardcoded. 28H still needs to choose whether the matrix opens on all relevant inventory, unused eligible items, or another classification.

December all-inventory matrix from live DAX against `kinfield-evidence-3`:

| Item type | ≤30 days | 31–60 days | 61–90 days | 91–180 days | 181–365 days | >365 days | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Report | 7 (9.5%) | 6 (8.1%) | 4 (5.4%) | 7 (9.5%) | 19 (25.7%) | 3 (4.1%) | 46 (62.2%) |
| Semantic model | 2 (2.7%) | 1 (1.4%) | 2 (2.7%) | 4 (5.4%) | 5 (6.8%) | 14 (18.9%) | 28 (37.8%) |
| Grand total | 9 (12.2%) | 7 (9.5%) | 6 (8.1%) | 11 (14.9%) | 24 (32.4%) | 17 (23.0%) | 74 (100%) |

December unused-eligible matrix:

| Item type | 181–365 days | >365 days | Total |
| --- | ---: | ---: | ---: |
| Report | 5 (38.5%) | 1 (7.7%) | 6 (46.2%) |
| Semantic model | 2 (15.4%) | 5 (38.5%) | 7 (53.8%) |
| Grand total | 7 (53.8%) | 6 (46.2%) | 13 (100%) |

All six age buckets contain inventory in the latest assessment. Unknown remains available for missing or invalid creation dates. The unused-eligible population is concentrated in the two oldest buckets because unused eligibility requires age of at least 90 days.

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

December stale rows: 7, including 5 reports and 2 models with `No associated report`. Distinct stale models: 5. Distinct affected reports: 5.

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

December official orphans: 5 items. Items without an active employee owner: 10. Approved non-person ownership: 5 items. These populations are not the same.

## Remaining 28H decisions

- Default unused-content matrix population.
- Whether the stale table shows only stale models or also fresh and insufficient-evidence rows.
- Whether the orphaned table uses official orphans or items without an active employee owner.
- Display precision for days since last successful refresh. Classification continues to use hours.
- Which workspace role a page-level slicer uses when a visual mixes report and model grains.
