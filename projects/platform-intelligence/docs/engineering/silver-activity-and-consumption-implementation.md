# Silver activity and consumption implementation

## Taxonomy

Silver consumes the shared versioned file `config/activity-operations.json`, version `kinfield-activity-ops-1`. Gold continues to read the same file. Historical analytical results were not regenerated.

Categories remain consumption, creation and authoring, maintenance and upkeep, administration and governance, other, and unclassified. Unknown operations remain unclassified.

## Canonical events

`activity_event` preserves native event identity, original operation name, occurrence time, actor, workspace, report, and model identifiers. Duplicate observations of the same native event identity do not inflate canonical counts. Distinct events that share user, operation, artifact, and timestamp remain distinct.

## Attribution

Direct report and model references are preserved. Qualifying report consumption is attributed to a semantic model only through a historically eligible report-model binding. Later bindings are not used to reinterpret earlier events. Field, measure, page, and visual consumption are not inferred.

On the metadata baseline, ViewReport events occurred before the binding observation became available. Indirect model attribution is therefore recorded as `missing_historical_binding`. On the operational validation baseline, inventory is available before the events, so indirect and cross-workspace attribution succeed.

## Coverage

`activity_coverage_period` records extraction-window status by day. A complete empty day is distinct from an unauthorized or failed day. The operational validation baseline records the August 15 gap as recovered after later evidence became available. The historical analytical recovery remains `kinfield-evidence-4` with recovered day `2026-08-15` available at `2026-09-10T00:00:00Z`.

The official Unused Content Rate is not calculated in this phase.
