# Historical attribution reconciliation

Baseline: `kinfield-evidence-4`.  
Previous Silver: DE-06F historical transformation.  
Corrected Silver: `silver-v2-de07a1-1` with attribution rule `silver-attribution-de07a1-1`.

No target resolution percentage was set.

## Population reconciliation

| Population | Count | Grain |
| --- | --- | --- |
| Canonical activity events | 19,997 | One canonical event |
| Qualifying consumption events | 19,953 | One classified consumption event |
| Direct report attribution rows | 19,992 | One report attribution per report-bearing event |
| Previous attribution rows | 39,949 | One attribution candidate |
| Corrected attribution rows | 39,967 | One attribution candidate |

Not every attribution row is a distinct consumption event. Direct report rows and model rows can coexist for the same event. Duplicate model consumption for the same event and model is prevented.

Extracted historical activity rows including duplicates:

| Operation | Extracted rows | DatasetId present |
| --- | --- | --- |
| ViewReport | 19,950 | 19,950 |
| CreateReport | 32 | See audit |
| EditReport | 4 | See audit |
| RefreshDataset | 3 | Present on non-consumption events |
| ExportReport | 2 | Present |
| DownloadReport | 1 | Present |
| AnalyzeInExcelDataset | 1 | Present |
| AnalyzeInExcelReport | 1 | Present |
| Other operations | 1 each | See audit |

Canonicalization reduced extracted duplicates to 19,997 events.

## Before and after

| Kind | Previous | Corrected |
| --- | --- | --- |
| `direct_report` | 19,992 | 19,992 |
| `indirect_model` | 19,196 | 4 |
| `event_level_model` | 0 | 19,947 |
| `missing_historical_binding` | 420 | 1 |
| `conflicting_historical_binding` | 336 | 0 |
| `direct_model` | 5 | 1 |
| `competing_structural_binding` | 0 | 22 |

Previous native direct model count was 5 because some report operations were previously treated as native model events when report identity was absent or classified differently. Corrected native direct model attribution is 1, matching the single `AnalyzeInExcelDataset` event. This is a documented semantic correction, not a coverage target.

## Original 420 missing-binding outcomes

| Disposition | Count | Operations |
| --- | --- | --- |
| Resolved using verified event-level evidence | 419 | ViewReport |
| Remain unresolved | 1 | ExportReport |
| Resolved using historically valid structural evidence | 0 | |
| Outside qualifying consumption | 0 | |

The remaining unresolved event is canonical event `17e41285dd5f323f2e47f4ad2e14c9af7d6480344a37295bc7a33839ded6533c`. Operation: `ExportReport`. Native `DatasetId`: `2cfecd7b-7a4c-559a-8133-b4d62a4d9d51`. Reason: `unverified_event_model_semantics`. The identifier is retained and is not used as consumption evidence.

360 of the original 420 missing-binding events occurred in April. Those April `ViewReport` events are included in the 419 event-level resolutions.

## Original 336 conflicting-binding outcomes

| Disposition | Count | Operations |
| --- | --- | --- |
| Resolved using verified event-level evidence | 336 | ViewReport |
| Remain conflicting for consumption | 0 | |
| Remain unresolved | 0 | |

All 336 events belong to report `9fcc9674-2d7d-524e-b94c-0b14cfdf858e`. The report has competing historical bindings to models `05c8c788-7299-5429-a051-255ccfc0fdda` and `920ad749-9415-5ea4-be6b-74a3a1a76634`. Event-level `ViewReport` evidence attributes consumption to the event `DatasetId`. Twenty-two competing structural binding rows remain, with `counts_as_consumption=false`. Structural lineage was not rewritten.

## Model previously reported without resolved consumption

Model `a118e99c-cf4d-5817-a886-8209275d2426` is present. Corrected evidence now contains one `event_level_model` consumption attribution. Silver does not classify the model as unused.

## Affected scope

- Reports: all report-bearing consumption events with verified `ViewReport` model identifiers, including the previously conflicting report.
- Models: models referenced by verified `ViewReport` `DatasetId` values, including `a118e99c-cf4d-5817-a886-8209275d2426`.
- Workspaces: workspaces containing those reports and models.
- Periods: April through December 15, with the original versus restated August distinction preserved.

## Walkthroughs

Verified event-level attribution: a historical `ViewReport` event with `DatasetId` resolving to a canonical model produces `direct_report` plus `event_level_model`.

Historical binding fallback: historical `DownloadReport` produces `direct_report` plus `indirect_model` when a historically valid binding exists. The unverified `DatasetId` is retained and not used as Priority 1 evidence.

Unverified event identifier: the remaining `ExportReport` missing-binding event retains `native_model_id` and remains unresolved.

Structural conflict: `ViewReport` events on report `9fcc9674-2d7d-524e-b94c-0b14cfdf858e` receive event-level consumption attribution. Competing structural bindings are preserved separately.

Unresolved model consumption: the remaining `ExportReport` outcome is unresolved. It is not a zero-consumption result.

Original versus restated cutoff: original August 31 cutoff `2026-09-01T00:00:00Z` selected 10,531 events. Restated cutoff `2026-09-16T00:00:00Z` selected 10,599 events. The 68 recovered August 15 events appear only in the restated context. The measurement period remains August 31.
