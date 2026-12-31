# Silver relationship edge implementation

Status: DE-06D.

## Grain

`relationship_edge` stores one relationship observation. Canonical current edges are a DuckDB view over those observations. Transitive paths are computed at query time.

## Direction

Containment: container → contained object.

Placement: workspace → capacity.

Binding: report → semantic model.

Structural reference: visual → model object.

Expression dependency: dependent object → referenced object.

Impact analysis uses reverse traversal. Reverse edges are not stored as independent observed facts.

## Evidence classification

Implemented values:

- `direct`: source-reported Scanner or native relationship
- `definition`: native definition containment or reference
- `resolved`: explicit reference resolved to a logical object
- `parsed`: static expression dependency
- `derived`: inventory containment
- `unresolved`: target not resolved

Parsed and derived edges are not promoted to directly observed relationships.

Metadata-baseline edge counts by evidence type: derived 80, definition 373, direct 95, resolved 80, parsed 211, unresolved 1.

## Implemented relationship types

- `tenant_contains_workspace`
- `workspace_contains_artifact`
- `report_contains_page`
- `page_contains_visual`
- `model_contains_table`
- `table_contains_column`
- `table_contains_measure`
- `table_contains_partition`
- `calculation_group_contains_item`
- `workspace_assigned_to_capacity`
- `report_bound_to_model`
- `visual_references_measure`
- `visual_references_column`
- `model_relationship_endpoint`
- `expression_depends_on`
- `model_references_upstream_dataflow`
- `model_references_upstream_dataset` when Scanner returns the relationship

Hierarchy-to-column lineage is not claimed. Hierarchy levels were not persisted in the approved schema.

## Deduplication

Repeated unchanged observations remain historical rows. Canonical views keep one current edge per source, type, and target. Scanner and definition overlap does not erase source-specific observations.
