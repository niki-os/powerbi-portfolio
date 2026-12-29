# Inventory Hygiene measures

Official KPI actuals remain stored assessment results. Diagnostic measures count curated assessment-relative facts. A diagnostic filter can change a diagnostic measure. It must not change an official score or an official actual.

## Assessment context

Diagnostic measures use `Assessment In Scope`. One selected assessment is used as-is. An unfiltered model uses 15 December 2026. Two or more explicit selections return blank.

## Inventory and unused content

| Measure | Definition |
| --- | --- |
| Inventory Item Count | Distinct `FactInventoryItem[Item Key]` in the selected assessment and current diagnostic filters. |
| Eligible Item Count | Inventory items with `Unused KPI Eligible = TRUE`. |
| Used Eligible Item Count | Inventory items classified `eligible_used`. |
| Unused Eligible Item Count | Inventory items classified `eligible_unused`. |
| Newly Created Item Count | Inventory items classified `new_content`. |
| Insufficient Evidence Item Count | Inventory items classified `insufficient_evidence`. |
| Inventory Item Count % of Grand Total | Distinct item count divided by the same measure after item-type and age-bucket grouping is removed. Usage, workspace, evidence, and assessment filters remain. Item workspace filters come from `DimAssessmentWorkspace`. |
| Unused Content Rate Diagnostic | Unused eligible items divided by eligible items in the current diagnostic filter context. |
| Official Unused Content Actual | Stored `unused_content_rate` actual for the selected assessment. |

The percentage measure is a share of the selected diagnostic population, not a share of the official KPI denominator. For a nonempty population, the matrix grand total is 100%. Empty populations return blank.

## Stale content

| Measure | Definition |
| --- | --- |
| Refresh Dependent Model Count | Distinct refresh-dependent models with usable successful-refresh evidence. |
| Stale Semantic Model Count | Refresh-dependent models classified stale. |
| Fresh Semantic Model Count | Refresh-dependent models classified fresh. |
| Insufficient Refresh Evidence Model Count | Refresh-dependent models without usable successful-refresh evidence. |
| Reports Affected By Stale Models | Distinct reports bound to a stale model. This is not the stale-model count. |
| Stale Content Rate Diagnostic | Stale models divided by refresh-dependent models with usable evidence, in the current diagnostic filter context. |
| Official Stale Content Actual | Stored `stale_content_rate` actual. |

Model counts come from `FactModelFreshness`. Report counts come from `FactReportModelBinding`. Report duplication cannot inflate model counts.

## Orphaned content

| Measure | Definition |
| --- | --- |
| Ownership Assessed Item Count | In-scope items with resolved ownership. |
| Orphaned Item Count | Items with official orphan classification. |
| Valid Ownership Item Count | Items with valid active-employee or approved non-person ownership. |
| Items Without Active Employee Owner | Items with no active employee owner, including approved non-person ownership. |
| Approved Non Person Ownership Item Count | Items whose valid ownership is an approved service or group. |
| Insufficient Ownership Evidence Item Count | In-scope items with missing or unresolved ownership. |
| Orphaned Content Rate Diagnostic | Official orphans divided by ownership-assessed items in the current diagnostic filter context. |
| Official Orphaned Content Actual | Stored `orphaned_content_rate` actual. |

Item counts come from `FactInventoryItem`. `FactItemOwner` is for owner-level investigation and is not used for official item counts.

## Reconciliation

When no diagnostic filter other than the assessment is applied, and the official KPI is available:

- Unused eligible and unused counts equal the official unused numerator and denominator.
- Stale and refresh-dependent model counts equal the official stale numerator and denominator.
- Orphaned and ownership-assessed counts equal the official orphan numerator and denominator.

Original August unused content remains insufficient. Restated August unused content is independently available.
