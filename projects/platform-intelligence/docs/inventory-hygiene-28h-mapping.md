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

Default population is not hardcoded. 28H still needs to choose whether the matrix opens on all relevant inventory, unused eligible items, or another classification.

December all-inventory matrix from the exported facts:

| Item type | ≤30 days | 181–365 days | Total |
| --- | ---: | ---: | ---: |
| Report | 2 (2.6%) | 46 (60.5%) | 48 |
| Semantic model | 0 | 28 (36.8%) | 28 |
| Grand total | 2 | 74 | 76 (100%) |

December unused-eligible matrix: 5 reports and 8 semantic models, all in `181–365 days`.

Canonical December evidence does not populate every age bucket. Unknown remains available for missing or invalid creation dates.

## Stale-content table

| Role | Object |
| --- | --- |
| Report name | `FactReportModelBinding[Report Name]` |
| Workspace name | `FactReportModelBinding[Workspace Name]` |
| Semantic model name | `FactReportModelBinding[Semantic Model]` |
| Last successful refresh date | `FactReportModelBinding[Last Successful Refresh Date]` |
| Days since last successful refresh | `FactReportModelBinding[Days Since Last Successful Refresh]` |
| Stale classification filter | `DimFreshnessClassification[Freshness Classification]` = Stale, or `FactReportModelBinding[Stale Status]` |
| Applicable freshness threshold | `FactReportModelBinding[Max Age Hours]` and `FactReportModelBinding[Freshness Class]` |
| Evidence status | `FactReportModelBinding[Refresh Evidence Status]` and `FactReportModelBinding[Binding Evidence Status]` |
| Default sorting field | `FactReportModelBinding[Days Since Last Successful Refresh]` descending, then `FactReportModelBinding[Report Name]` |

Model workspace identity is `FactReportModelBinding[Model Workspace Name]`. Report counts must not be used as the stale-content KPI numerator.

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

December official orphans: 5 items. Items without an active employee owner: 10. Approved non-person ownership: 5 items. These populations are not the same.

## Remaining 28H decisions

- Default unused-content matrix population.
- Whether the stale table shows only stale models or also fresh and insufficient-evidence rows.
- Whether the orphaned table uses official orphans or items without an active employee owner.
- Display precision for days since last successful refresh. Classification continues to use hours.
