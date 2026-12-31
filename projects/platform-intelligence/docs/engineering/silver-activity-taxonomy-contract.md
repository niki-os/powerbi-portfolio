# Silver activity taxonomy contract

Status: implemented in DE-06E. Silver consumes `config/activity-operations.json` version `kinfield-activity-ops-1`. Gold continues to read the same file until DE-07 cutover.

## Approved decision

Reusable activity classification moves to Silver. Gold keeps KPI eligibility, windows, aggregations, and business thresholds. Competing classifiers are not maintained.

## Current taxonomy

The current mapping is `config/activity-operations.json`, version `kinfield-activity-ops-1`. Categories are consumption, creation and authoring, maintenance and upkeep, administration and governance, other, and unclassified. Operation meaning comes from documented operation semantics, not from the operation name alone.

## Standardized event

`activity_event` stores event identity, operation, event timestamp, actor, target resource, workspace, capacity where present, source identifiers, completeness, and lineage.

`activity_classification` stores taxonomy version, category, and classification status.

`activity_attribution` stores direct and indirect attribution.

## Attribution

Distinguish:

- Direct report activity
- Direct model activity
- Direct workspace activity
- Indirect model attribution through historical report bindings
- Unresolved attribution
- Unsupported attribution

Not every report activity is propagated to its model. Qualifying operations are evaluated individually. Direct and indirect attribution must not double count.

## Gold compatibility

DE-06E must reproduce the current `kinfield-activity-ops-1` classifications for the evidence-4 pipeline. DE-07 validates that KPI results remain unchanged unless an independently identified defect is approved. Existing KPI definitions are unchanged in DE-06A.
