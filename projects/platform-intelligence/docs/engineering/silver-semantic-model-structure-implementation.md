# Silver semantic model structure implementation

## Formats

TMSL is parsed from `model.bim`. TMDL is parsed with a documented subset parser. Scanner dataset tables, columns, measures, relationships, roles, and expressions are standardized as supplementary observations with `source_id = powerbi.workspace_scanner`.

## Standardized objects

Tables, columns, measures, partitions, relationships, calculation groups, calculation items, hierarchies, roles, table permissions, and column permissions are implemented according to the approved catalog.

Calculated columns are identified from native calculated-column evidence, such as a TMDL assignment or TMSL calculated type. Calculated tables are identified from calculated partition sources. Names are not used to infer calculation status.

Relationship active state is preserved when the native attribute is present. Missing active-state attributes remain null.

## Restricted expressions

Measure DAX, calculated-column DAX, calculation-item DAX, partition expressions, shared expressions, and role filters are stored in `model_expression`. Ordinary measure observations store `has_expression` only.

## Cultures

The approved DE-06C catalog has no culture table. Culture names observed in TMDL or TMSL remain in the native definition and parser coverage notes.

## Scanner reconciliation

Scanner and native definition observations are both retained. Current model-table views prefer `fabric.semantic_model_definition` and fall back to Scanner according to the approved authority rules.
