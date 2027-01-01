# Silver event-level model attribution contract

Attribution rule version: `silver-attribution-de07a1-1`.  
Previous rule version: `silver-attribution-de06e-1`.  
Taxonomy version: `kinfield-activity-ops-1`.  
Machine-readable policy: `config/contracts/silver/attribution-policy.json`.

## Hierarchy

For qualifying report consumption events:

1. Use a verified event-level model identifier when the operation is classified as qualifying consumption, the source contract establishes that the identifier represents the model involved in the activity, the identifier resolves to a canonical model, the evidence is available at the assessment cutoff, and no unresolved event-level ambiguity remains.
2. Otherwise use a historically valid report-model binding.
3. Otherwise preserve an unresolved outcome with an explicit reason code.

Event-level attribution establishes event-level model consumption evidence only. It does not create, backdate, or modify a structural binding.

## Verified operation

`ViewReport` is the only report consumption operation with verified event-level `DatasetId` semantics in this phase.

Unverified report operations remain on historical binding fallback: `DownloadReport`, `ExportReport`, `PrintReport`, `AnalyzeInExcel`, and `AnalyzeInExcelReport`.

`AnalyzeInExcelDataset` remains native direct model consumption.

## Contract fields

`activity_attribution` preserves:

- Activity event identity
- Attributed entity identity
- Attribution kind and method
- Native source model identifier
- Source operation
- Taxonomy version
- Attribution rule version
- Structural binding reference where used
- Resolution status
- Unresolved reason
- Conflict status
- Evidence availability
- Provenance

## Kind distinctions

| Kind | Meaning | Counts as model consumption |
| --- | --- | --- |
| `direct_report` | Direct report attribution | Report consumption only |
| `direct_model` | Native model-operation attribution | Yes |
| `event_level_model` | Verified event-level model identifier | Yes |
| `indirect_model` | Historically valid binding fallback | Yes |
| `competing_structural_binding` | Structural observation that disagrees with verified event-level evidence | No |
| `missing_historical_binding` | No historically valid binding and no verified event-level evidence | No |
| `conflicting_historical_binding` | Material structural conflict without verified event-level resolution | No |
| `unresolved_model` | Identifier present but canonical model unresolved | No |

## Duplicate prevention

One model-consumption attribution is retained per activity event and canonical model. Competing structural candidates are preserved and are not counted as additional consumption events.

## Structural lineage

`report_model_binding` remains independently derived from structural observations. Historical binding count remained 2,740 after attribution correction.

When verified event-level evidence disagrees with a structural observation, both evidence sources are preserved. Structural disagreement does not automatically invalidate verified event-level evidence. Event-level evidence does not rewrite structural lineage.

## Prohibited behavior

- Current bindings are not substitutes for missing historical evidence.
- Effective dates are not fabricated.
- Attribution is not resolved solely to increase coverage.
- Unresolved model attribution is not classified as non-consumption.
- Qualifying consumption taxonomy semantics were not changed.
