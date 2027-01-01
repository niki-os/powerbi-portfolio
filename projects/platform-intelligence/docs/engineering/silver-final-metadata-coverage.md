# Silver final metadata coverage

Denominator: 97 cataloged metadata attributes.

DE-07A.1 did not change metadata acquisition coverage. The supplementary attribute audit is separate and is documented in `silver-supplementary-attribute-audit.md`. Metadata coverage remains:

| Coverage | Count |
| --- | --- |
| Acquired or acquired if returned | 84 |
| Implemented mappings | 85 |
| Independently validated mappings | 83 plus a documented DAX subset |
| Implemented incomplete | 1 (`dependency.upstream_dataset`) |
| Deferred | 11 |
| Excluded | 1 (`usage.field.consumed`) |

`usage.activity.operation` and `usage.refresh.history` are now independently validated against Bronze payloads.

The attribute validation matrix contains independently validated examples. Unsupported or deferred attributes are not counted as validated.

## Retained limitations

- Bookmark extraction
- Hierarchy-level persistence
- Cultures and translations
- Comprehensive DAX parsing
- Comprehensive M parsing
- SQL column lineage
- XMLA
- Get Pages
- Actual field-level consumption
- Undocumented Scanner relationship schema
