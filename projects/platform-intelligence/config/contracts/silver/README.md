# Proposed Silver contracts

These files are the DE-06A proposed Silver architecture contracts.

Status: `proposed_de06a_design`. Owner approval is required before DE-06B implementation.

They are logical contracts. They do not implement Silver tables, parsers, or transformations.

| File | Purpose |
| --- | --- |
| `table-catalog.json` | Proposed tables, grains, phases, and classifications |
| `column-schemas.json` | Column-level logical and Arrow types |
| `entity-keys.json` | Primary, natural, parent, and foreign keys |
| `relationships.json` | Proposed relationship endpoints |
| `source-mappings.json` | Source contracts per table |
| `source-authority.json` | Attribute-level authority rules |
| `metadata-acquisition-mapping.json` | Mapping of all 97 acquisition attributes |
| `completeness-rules.json` | Completeness statuses |
| `data-quality-rules.json` | Validation categories |
| `sensitivity-classifications.json` | Sensitivity classes and restricted tables |
| `implementation-phases.json` | Phase assignment per table |
| `gold-compatibility.json` | Legacy Silver to proposed Silver mappings |

Validate with:

```text
python validation/validate_de06a_contracts.py
```

Contract validation does not establish transformation correctness. Acquisition coverage remains 84 of 97 and is independent of Silver design coverage.
