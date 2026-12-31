# Silver lineage completeness and conflicts

Status: DE-06D.

## Completeness layers

These measures remain distinct:

- Metadata acquisition
- Structural standardization
- Canonical identity resolution
- Reference extraction
- Reference resolution
- Expression dependency extraction
- Relationship completeness
- Traversal completeness

A resolved edge does not establish complete lineage for its source object. Zero known dependencies is not proof of no dependencies when parser coverage is partial or unsupported.

## Unresolved references

Metadata baseline unresolved references:

- One historical Scanner binding for report `0692b304-977c-03e5-40ba-71e6d9b1c399` with a missing native model identifier
- Seven calculation-item references to `[Year-over-Year Change]` that are not unique model measures

The lineage fixture preserves historical unresolved bindings to model `c9999999-9999-4999-8999-999999999999` and incomplete visual field references while the target model is unacquired.

Incomplete inventory is not classified as a confirmed broken reference.

## Source conflicts

Conflicts are stored when contemporaneous or latest source observations disagree.

- Report `620f5a58-b77c-1805-fede-83221c3db520`: Scanner and definition `dataset_id` disagree
- Lineage fixture conflict report: Scanner `MDL_B` versus definition `MDL_A`
- Lineage fixture workspace A after reassignment: latest Scanner capacity remains Capacity 1 while latest admin capacity is Capacity 2

A later capacity reassignment is stored as a new assignment observation. Historical Capacity 1 rows are not rewritten.

Restricted competing values are not copied into ordinary conflict tables.

## Impact language

Consumers should use:

- Known dependent reports
- Known referencing visuals
- Potentially affected objects
- Incomplete impact assessment

No deletion recommendation is produced. Absence of a known dependency is not evidence that a change is safe.
