# Silver report-model binding implementation

Status: DE-06D.

## Evidence

Bindings are constructed from:

- Scanner or admin report `dataset_id`
- Native PBIR `definition.pbir` dataset references

Each source observation remains a separate `report_model_binding` row.

## Authority

Approved rule `report.dataset_id`:

- Preferred: `fabric.report_definition`
- Fallback: `powerbi.workspace_scanner`
- Conflict: preserve both

Current binding views prefer the latest eligible definition observation, then Scanner.

## Same-workspace and cross-workspace

Sales Performance report `ec6c7718-2445-b9e6-1172-c328b7acc143` is in workspace `3152c861-3637-3245-b441-7dcc35ff534e` and binds Model 1 `a16f2a97-234f-0c76-a330-baca31659b4d` in the same workspace.

Operational Performance report `8c3a31a8-d63c-6c55-53f0-0cc6a5c14030` is in workspace `c7b24231-a67a-37f8-b7ae-73792043a613` and binds Model 1 in workspace `3152c861-3637-3245-b441-7dcc35ff534e`.

The report workspace is not assumed to be the model workspace.

## Shared model

Nine current reports resolve to Model 1. The semantic model identity is not duplicated.

## Sales Performance identifier discrepancy

Two fictional reports share the display name Sales Performance:

| Report identifier | Report key | Workspace | Bound model |
| --- | --- | --- | --- |
| `ec6c7718-2445-b9e6-1172-c328b7acc143` | `f0c654eb28515a55c34fdda553b83c495c67c671985eae1a38b5297065df579c` | `3152c861-3637-3245-b441-7dcc35ff534e` | Model 1 `a16f2a97-234f-0c76-a330-baca31659b4d` |
| `b1c9bc25-f508-4abe-5b3e-caf893d53fcc` | `5a5c4d2d4e4988035b5ee137e65ab52083b96f9fb73bdaf72fdaaff62d8f0ee1` | `c7b24231-a67a-37f8-b7ae-73792043a613` | `7d80da8d-051b-e529-b637-796328910224` |

These are different fictional report instances. The identifiers are not interchangeable. The required Model 1 walkthrough uses `ec6c7718-2445-b9e6-1172-c328b7acc143`.

## Unresolved and conflicting bindings

Report `0692b304-977c-03e5-40ba-71e6d9b1c399` has one Scanner observation with no model identifier. That historical binding row remains unresolved. Other Scanner observations and the native definition reference Model 1. Current binding views prefer the definition observation and resolve the report to Model 1.

Report `620f5a58-b77c-1805-fede-83221c3db520` has Scanner `dataset_id` `a16f2a97-234f-0c76-a330-baca31659b4d` and definition reference `7d80da8d-051b-e529-b637-796328910224`. Both observations are preserved. Authority selects the definition value. The conflict is stored in `source_conflict`.

Names are not used to infer a binding. A missing target model is not fabricated.

## Historical resolution

A binding is resolved only against model inventory eligible at that observation. Later acquisition of a previously missing model does not rewrite the earlier unresolved observation. Current views may re-resolve when the target is now present.
