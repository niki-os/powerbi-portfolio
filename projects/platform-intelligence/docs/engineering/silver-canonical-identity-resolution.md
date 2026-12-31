# Silver canonical identity resolution

Status: DE-06D implementation.

## Distinctions

- Logical semantic model identity: tenant plus native model identifier
- Logical table, column, and measure identity: parent-scoped structural key
- Source-specific representation: Scanner, TMDL, or TMSL observation
- Native identifier: tenant artifact identifier
- Native lineage tag: TMDL or TMSL `lineageTag` when acquired
- Name-based fallback: parent-scoped exact name when no reliable lineage tag exists
- Unresolved equivalence: preserved when tags or parents conflict

Display names are not global identities. Objects are not merged across unrelated semantic models.

## Resolution order

1. Tenant and artifact identity
2. Native structural identifiers when acquired
3. Lineage tags
4. Approved parent-scoped identity rules
5. Exact parent-scoped names only as fallback

Rename continuity is established only when a reliable lineage tag is present. Similar names or expressions are not sufficient.

## Cross-format behavior

Scanner observations in the metadata baseline do not include lineage tags. TMDL and TMSL observations in that baseline also lack lineage tags. Those objects resolve by parent-scoped name within one semantic model.

The isolated lineage fixture adds `lineageTag: lineage-revenue-0001` to Sales Revenue. Scanner Revenue without a tag reconciles to the same logical measure. A later TMDL observation renames the measure to `Net Revenue` with the same tag. The logical `measure_key` remains stable and the current identity name becomes `Net Revenue`.

Late-arriving older TMDL evidence that still uses `Revenue` does not restore the earlier name as current.

## Ambiguity

If one parent-scoped name is associated with more than one lineage tag, equivalence is not fabricated. Source-specific representations remain available. The unresolved equivalence is persisted in `unresolved_reference` with reason `unresolved_cross_format_equivalence`.

The lineage fixture Model B Sales Revenue has Scanner evidence without a tag plus two TMDL observations with different tags. Three logical keys remain, and the unresolved equivalence is recorded.

The lineage fixture also contains a measure and a column both named `AmbiguousName`. They remain distinct object types.

## Negative rename case

DE-06C structural fixtures still demonstrate that a rename without lineage evidence creates a new name-based identity. DE-06D does not weaken that rule.

## Consumer guidance

Canonical consumers should count one logical measure when Scanner and definition observations resolve to the same key. Source-specific inspection remains available through observation tables.
