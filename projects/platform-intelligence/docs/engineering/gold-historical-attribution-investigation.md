# Gold historical attribution investigation

Investigation date: 31 December 2026. Evidence: historical Silver v2 `kinfield-evidence-4` and isolated DuckDB queries. Non-production.

## Verified populations

| Outcome | DE-06F reported | DE-07A verified | Grain |
| --- | ---: | ---: | --- |
| Activity events | 19,997 | 19,997 | one activity event |
| Consumption events | not restated as a single DE-06F total | 19,953 | classified consumption |
| ViewReport events | | 19,947 | operation |
| Attribution rows | | 39,949 | one attribution per event and target |
| direct_report | 19,992 | 19,992 | report target |
| indirect_model | 19,196 | 19,196 | historically bound model |
| missing_historical_binding | 420 | 420 | unresolved model attribution |
| conflicting_historical_binding | 336 | 336 | conflicting model attribution |
| direct_model | 5 | 5 | model-only event |

All 420 missing-binding events and all 336 conflicting-binding events are qualifying consumption events.

## Affected populations

- Missing historical binding: 25 reports, 5 workspaces, 17 event-supplied model identifiers.
- Conflicting historical binding: 1 report `9fcc9674-2d7d-524e-b94c-0b14cfdf858e`, 1 workspace `e269a061-9662-5bca-b7ed-0b0b31ce7aa2`.
- Missing by month: April 360, June 8, July 4, August 9, September 13, November 20, December 6.
- Conflicts by month: October 112, November 152, December 72.
- Historical bindings: 2,740 observations, all with null `effective_start_at`. 1,370 resolved and 1,370 unresolved.
- Unresolved references: 1,370, sample kind `missing_native_identifier` with target `missing-model-id`.

## Root causes

### Missing historical bindings

All 420 missing events carry an event `model_id`. The missing outcome is therefore not caused by a missing activity model identifier.

Silver v2 `_binding_covers_event` uses effective time when present. Historical bindings have no effective start. Coverage then requires source observation time on or before the event. `_historical_binding` returns `missing_historical_binding` when no eligible binding exists or the chosen binding has no `model_id`.

April accounts for 360 of 420 missing events. Representative reports such as `825fb43c-7432-5665-903e-95f1f5de1589` have missing events only from 1 April through 6 April. That pattern is consistent with consumption occurring before a covering binding observation, not with absent event model identifiers.

Unresolved binding observations with missing native model identifiers are genuine source incompleteness. Silver correctly refuses to fabricate a historical binding.

### Conflicting historical bindings

The single conflicting report has 15 resolved observations of model `05c8c788-7299-5429-a051-255ccfc0fdda`, 3 resolved observations of model `920ad749-9415-5ea4-be6b-74a3a1a76634`, and 18 unresolved observations. Because effective time is absent, Silver v2 cannot order a unique historical relationship. When the latest observation-time pool contains more than one model identifier, attribution is `conflicting_historical_binding`.

This is a genuine source conflict combined with missing historical effective time. It is not evidence of non-consumption. Event `evt-20261030-00005` still carries report and model identifiers and remains a direct report view.

### Legacy versus Silver v2 selection

Legacy Gold unused-content attribution uses the latest `report_snapshot.dataset_id` on or before the event day. For `report_and_bound_model`, legacy also falls back to the event dataset identifier when no snapshot binding is found.

Silver v2 does not backdate relationships and does not use the event model identifier as a fabricated historical binding. That behavior matches the approved unused-content wording that a report attributes the historically bound model when the binding is known. It can differ from the legacy implementation.

## Representative walkthroughs

Missing binding: `evt-20261130-00080`, report `6d69e0cc-fcf9-57a1-8c2c-5f985b91f0fc`, event model `b373e518-3eaa-574a-a14d-07f14cf38546`, workspace `f35854a5-84c9-5152-9365-75b293b5d9ce`, `ViewReport` at `2026-11-30 04:20:00-05`. Direct report attribution can still succeed. Model attribution remains missing.

Conflict: `evt-20261030-00005`, report `9fcc9674-2d7d-524e-b94c-0b14cfdf858e`, event model `05c8c788-7299-5429-a051-255ccfc0fdda`. Binding observations for that report include two resolved model identifiers and unresolved rows.

## Effect on Unused Content Rate and model-level consumption

Report-level unused status can still be evaluated from direct report views. Model-level unused status is incomplete where historical binding is missing or conflicting.

Sixteen of the 17 event-supplied models on missing or conflicting events also have resolved indirect or direct model attribution elsewhere. Model `a118e99c-cf4d-5817-a886-8209275d2426` has no resolved model attribution in the historical Silver v2 population. That model must not be classified unused solely because attribution is unresolved.

December 15 legacy Unused Content Rate remains 13 / 48 = 0.2708333333333333. DE-07A did not recalculate an official replacement.

## Proposed corrections

1. Do not classify unresolved or conflicting model attribution as unused.
2. Preserve missing and conflicting attribution as incomplete model-consumption evidence.
3. Do not fabricate historical bindings or backdate relationships.
4. Keep event model identifiers as activity evidence, distinct from historical binding evidence.
5. Owner decision D-07A-ATTR-01: whether Gold unused-content model attribution may use the event model identifier when the historical binding is unknown. Recommendation: do not use that fallback unless the owner explicitly approves it. The approved catalog says attribution occurs when the binding is known.
6. No broad Silver reopen is required for attribution. Missing effective time and missing native model identifiers are source limitations. Gold must consume those states honestly.

## Materiality

Attribution conflicts are understood. They are not, by themselves, a Silver transformation defect. They become a Gold semantic risk if unused-content logic treats missing model attribution as non-consumption.
