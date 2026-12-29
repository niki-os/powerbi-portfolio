# Inventory Hygiene analytical architecture

This document records the Prompt 28G architecture assessment and the design selected before implementation. Official KPI definitions remain the contracts in `docs/kpi-catalog.md`.

## Current architecture

Gold currently stores official actuals on `FactAssessmentKPI` and contributing entities on `FactKPIContribution`. Contribution rows carry an entity id, a December-resolved display name, a role, and a reason code. They do not carry age, usage, refresh timestamps, ownership sets, historical workspace placement, or report-to-model bindings.

`DimWorkspace`, `DimContent`, and `DimSemanticModel` describe 15 December identity. Historical names and placement stay on snapshot facts that the semantic model does not import. Activity and refresh event facts exist in Gold and are also not imported.

Assessment context is `assessment date|assessment version`. Original and restated 31 August assessments have different evidence cutoffs. Official scores are stored results. Diagnostic filters must not recalculate them.

## Why the current model is insufficient

The Inventory Hygiene page needs three diagnostic populations:

- An item-type by age-bucket matrix of distinct inventory items.
- A report-level table of content associated with stale semantic models.
- An item-level table of orphaned content, plus owner-level investigation.

`FactKPIContribution` cannot support those visuals. It has no age bucket, usage classification, refresh timestamp, ownership classification, or historical binding. Relating contribution rows to the 15 December dimensions would apply current names and workspace placement to historical assessments. Scanning raw activity or refresh events in DAX would repeat expensive work and would not preserve assessment cutoffs.

The stale-content KPI is evaluated at semantic-model grain. The requested stale table is primarily at report-to-model grain. Those grains cannot share one fact without inflating model counts.

## Approaches evaluated

| Approach | Decision | Reason |
| --- | --- | --- |
| Extend `FactKPIContribution` | Rejected | Wrong grain and missing diagnostic attributes. Contribution rows remain the official numerator/denominator audit trail. |
| One generic diagnostic fact for all three KPIs | Rejected | Unused and orphaned diagnostics are item grain. Stale diagnostics need both model grain and report-to-model grain. |
| Separate fact table per KPI with duplicated inventory | Rejected | Unused and orphaned both need the same assessment-relative item inventory. |
| Assessment-relative item inventory plus model freshness and binding facts | Selected | Matches the grains, preserves history, and can be reused by later subjects. |
| Import raw activity and refresh history | Rejected | Curated assessment-relative facts are sufficient and scale better. |
| Relate diagnostics to 15 December dimensions for names | Rejected | Current identity must not be applied retrospectively. |
| Effective-dated Type 2 dimensions for every attribute | Deferred | Assessment snapshots already freeze the attributes needed for diagnostics. Type 2 dimensions remain a later enterprise option. |

## Selected design

Gold materializes assessment-relative classifications. The semantic model imports those curated tables. DAX counts and ratios operate on the stored classifications.

```text
Silver snapshots, lifecycle, activity, refresh, ownership
        -> FactInventoryItem          assessment + item
        -> FactItemOwner              assessment + item + owner
        -> FactModelFreshness         assessment + semantic model
        -> FactReportModelBinding     assessment + report, or unbound model
        -> classification dimensions
        -> semantic model measures
Official KPI actuals and scores stay on the existing assessment facts.
```

### Grains

| Table | Grain | Role |
| --- | --- | --- |
| FactInventoryItem | Assessment version and content item | Inventory, unused-content, and orphaned-content diagnostics |
| FactItemOwner | Assessment version, item, and current owner row | Owner-level investigation without duplicating item counts |
| FactModelFreshness | Assessment version and semantic model | Stale-content KPI grain |
| FactReportModelBinding | Assessment version and report, plus one row for each model with no report | Future stale-content table grain |
| DimAssessmentWorkspace | Assessment version and workspace | Item and report workspace role |
| DimModelWorkspace | Assessment version and workspace | Semantic-model workspace role |
| DimAgeBucket | Age bucket | Chronological matrix columns, including Unknown |
| DimUsageClassification | Usage classification | Unused-content population filter |
| DimOwnershipClassification | Ownership classification | Orphaned-content population filter |
| DimFreshnessClassification | Freshness classification | Stale-content population filter |
| DimItemType | Item type | Matrix rows and future Fabric types |

`FactInventoryItem` is the reusable inventory foundation. Later subjects can add classifications without creating a second item snapshot.

### Historical attributes

Item name, workspace placement, workspace name, and report-to-model binding come from the latest snapshot on or before the assessment date. Missing historical values stay missing. The 15 December dimensions remain current identity tables and are not used as historical labels.

Creation age uses the UTC date of `created_at` and the assessment date. Today's date is never used. Negative ages are invalid and are classified Unknown. Missing or invalid creation evidence is Unknown, not the youngest bucket.

Inactivity age uses classified consumption, not creation age. Exact inactivity is assessment date minus the last qualifying consumption date when subsequent activity evidence is complete. Confirmed never-consumed items use creation date only when lifetime activity evidence is complete. Limited history produces a bounded minimum or Unknown. Creation-age buckets remain available for lifecycle analysis and are not the primary inactivity grouping.

### Relationship design

Diagnostic facts relate to `DimAssessment` so the existing assessment selector filters them. They also relate to the classification dimensions they use.

They do not relate to `FactAssessmentKPI`, score facts, or `FactKPIContribution`. Filtering a diagnostic population therefore cannot change official scores.

`FactReportModelBinding` is not related to `FactModelFreshness`. Model-level measures count `FactModelFreshness`. Report-level measures count binding rows. Both facts share `DimAssessment` and `DimFreshnessClassification`, so a freshness filter reaches both grains without a fact-to-fact path.

`FactItemOwner` relates to `DimAssessment` and to the item workspace role. Item counts still come from `FactInventoryItem`.

No bidirectional relationships are added.

Current `DimWorkspace`, `DimContent`, and `DimSemanticModel` stay unrelated to the diagnostic facts.

### Assessment-relative workspace filtering

`DimAssessmentWorkspace` cannot filter diagnostic facts if it relates only to `DimAssessment`. Relating it to both `DimAssessment` and a diagnostic fact would also create two paths from the assessment selector to that fact.

The selected design uses two role-playing dimensions and does not relate either one to `DimAssessment`:

| Role | Table | Active relationships |
| --- | --- | --- |
| Item and report workspace | `DimAssessmentWorkspace` | `FactInventoryItem`, `FactItemOwner`, and `FactReportModelBinding[Report Assessment Workspace Key]` |
| Semantic-model workspace | `DimModelWorkspace` | `FactModelFreshness` and `FactReportModelBinding[Model Assessment Workspace Key]` |

Both tables contain the same assessment-relative workspace snapshot. Assessment filtering stays on the direct fact-to-`DimAssessment` relationships. A workspace slicer filters the role that owns the visual. Selecting an assessment and a historical workspace intersects on the fact, so a workspace row from another assessment does not change the selected assessment's rows.

Unbound semantic models have a blank report workspace key. A report-workspace filter leaves those rows unmatched. A model-workspace filter still includes them. Official score facts do not relate to either workspace role, so diagnostic workspace filters cannot change official scores.

### Official versus diagnostic populations

The unused-content matrix can show all relevant inventory, unused eligible items, used eligible items, new content, or insufficient evidence. The official unused-content denominator remains eligible shared reports and models aged at least 90 days.

The stale-content table can list several reports for one stale model, and it retains stale models with no reports. The official stale-content rate remains stale refresh-dependent models divided by refresh-dependent models with usable successful-refresh evidence.

The orphaned-content table can show official orphans or items without an active employee owner. Those populations are not the same. Approved service or group ownership is valid under the current KPI contract and can still lack an active employee owner.

Official diagnostic reconciliation measures read the stored KPI numerator, denominator, and actual. They are not recalculated from a filtered diagnostic subset.

## KPI contract handling

Unused-content eligibility, the 90-day observation window, shared-workspace scope, and lifecycle evidence stay unchanged. Qualifying use is now classified consumption under `kinfield-unused-2`. Historical report-to-model attribution still applies to report consumption. Refresh, authoring, publishing, and administrative operations do not count as use.

Stale-content uses the latest `Completed` refresh whose end time is on or before the assessment day at 23:59:59 UTC. Classification uses elapsed hours against `max_age_hours`. A later failed refresh does not replace the last successful timestamp. Refresh evidence after the assessment is ignored.

Orphaned-content continues to use the ownership registry. Workspace administrators, item permissions, creators, activity, display names, and email patterns are not ownership evidence. Canonical evidence currently has at most one current owner row per item. The diagnostic engine evaluates the complete current ownership set so a later concurrent-owner case cannot mark an item orphaned when another valid owner remains. Missing ownership stays insufficient evidence, not a confirmed orphan. Because canonical evidence has no concurrent owners, official orphan actuals are expected to remain unchanged.

## Demonstration evidence

`kinfield-evidence-4` keeps the evidence-3 identifiers, seeds, and creation dates. It adds documented consumption operations beyond report views, plus refresh, edit, publish, share, and administrative events that must not reset inactivity. Some background reports no longer receive fill views so prolonged inactivity, download or export consumption, and direct semantic-model analysis can be observed. Views and other consumption events do not occur before an item exists.

The evidence-3 generator snapshot remains under `generation/history/kinfield-evidence-3/`. Unused-content definition `kinfield-unused-2` changes qualifying activity only. Scoring curves, weights, and grade boundaries are unchanged. Official unused actuals can change because the unused item set can change. Usage & Adoption actuals can also change because evidence-4 changes the ViewReport distribution while those KPI definitions remain ViewReport-based.

Concurrent mixed owners remain covered by isolated validation fixtures. Canonical evidence still has at most one current owner per item.

## Relationship diagram

```mermaid
flowchart LR
    DimAssessment --> FactInventoryItem
    DimAssessment --> FactItemOwner
    DimAssessment --> FactModelFreshness
    DimAssessment --> FactReportModelBinding
    DimAssessmentWorkspace --> FactInventoryItem
    DimAssessmentWorkspace --> FactItemOwner
    DimAssessmentWorkspace --> FactReportModelBinding
    DimModelWorkspace --> FactModelFreshness
    DimModelWorkspace --> FactReportModelBinding
    DimAgeBucket --> FactInventoryItem
    DimUsageClassification --> FactInventoryItem
    DimOwnershipClassification --> FactInventoryItem
    DimItemType --> FactInventoryItem
    DimItemType --> FactItemOwner
    DimFreshnessClassification --> FactModelFreshness
    DimFreshnessClassification --> FactReportModelBinding
    DimAssessment --> FactAssessmentKPI
    DimAssessment --> FactAssessmentPlatform
```

Official score facts remain on their existing paths. Diagnostic filters do not reach those facts.

## Future subject reuse

Later subjects can reuse `FactInventoryItem`, `DimAssessmentWorkspace`, `DimModelWorkspace`, `DimItemType`, and the assessment-key pattern. A new subject that needs both item and model workspace filters should keep the two roles separate. Governance can add access classifications to the same item snapshot. Semantic-model health can reuse `FactModelFreshness` and `FactReportModelBinding`. Usage and FinOps should keep event scans upstream and import curated assessment facts.

## Performance path

Kinfield diagnostics are small. Enterprise scale should keep event scans in Silver/Gold, partition assessment snapshots by assessment date, and import only curated facts. High-cardinality event text stays out of the semantic model. Demonstration timings are not production evidence.
