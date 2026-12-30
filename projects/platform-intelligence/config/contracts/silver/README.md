# Approved Silver contracts

These files are the approved Silver v2 architecture contracts.

Status: `approved_de06b`. The project owner approved the DE-06A architecture before DE-06B implementation.

They are logical contracts. Physical Parquet, DuckDB, and CSV implementations must conform to them.

| File | Purpose |
| --- | --- |
| `table-catalog.json` | Approved tables, grains, phases, and classifications |
| `column-schemas.json` | Column-level logical and Arrow types |
| `entity-keys.json` | Primary, natural, parent, and foreign keys |
| `relationships.json` | Relationship endpoints |
| `source-mappings.json` | Source contracts per table |
| `source-authority.json` | Attribute-level authority rules |
| `metadata-acquisition-mapping.json` | Mapping of all 97 acquisition attributes |
| `completeness-rules.json` | Completeness statuses |
| `data-quality-rules.json` | Validation categories |
| `sensitivity-classifications.json` | Sensitivity classes and restricted tables |
| `implementation-phases.json` | Phase assignment per table |
| `gold-compatibility.json` | Legacy Silver to Silver v2 mappings |

Validate with:

```text
python -m platform_intelligence validate-silver-contracts
```

DE-06B implements the tables assigned to that phase. `data_quality_issue` was moved from DE-06F to DE-06B so quality records can be produced with the first Silver v2 runtime. Later-phase tables remain unimplemented.
