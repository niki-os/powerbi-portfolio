# Fictional Silver v2 samples

These CSV files are actual Silver v2 transformation output from approved fictional baselines. They are not manually constructed rows.

- Default directory baseline: `kinfield-metadata-acquisition-1`
- Schema version: `silver-schema-0`
- Transformation version: `silver-v2-de07a1-1` for corrected historical and DE-07A.1 validation samples
- Tenant: `kinfield-fictional`

Isolated baselines:

- Historical analytical samples: [baselines/historical-kinfield-evidence-4](baselines/historical-kinfield-evidence-4)
- Operational validation samples: [baselines/operational-validation](baselines/operational-validation)
- Integration validation samples: [baselines/integration-validation](baselines/integration-validation)
- DE-07A.1 validation samples: [baselines/de07a1-validation](baselines/de07a1-validation)

Start with [table-index.csv](table-index.csv) and [sample-manifest.json](sample-manifest.json).

Restricted tables `model_expression`, `model_data_source`, and `semantic_model_definition_observation` are not published.

## Exploration

See [examples/exploration.sql](examples/exploration.sql), [examples/operational-exploration.sql](examples/operational-exploration.sql), and [examples/de06f-integration-exploration.sql](examples/de06f-integration-exploration.sql).
