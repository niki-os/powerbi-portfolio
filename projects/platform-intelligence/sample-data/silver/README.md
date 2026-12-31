# Fictional Silver v2 samples

These CSV files are actual DE-06B and DE-06C Silver v2 transformation output from the approved fictional metadata baseline. They are not manually constructed rows, and they are not the official `kinfield-evidence-4` analytical baseline.

- Evidence baseline: `kinfield-metadata-acquisition-1`
- Schema version: `silver-schema-0`
- Transformation version: `silver-v2-de06c-2`
- Tenant: `kinfield-fictional`

Start with [table-index.csv](table-index.csv) and [sample-manifest.json](sample-manifest.json).

Users, groups, and service principals are stored in `directory_principal` and distinguished by `principal_type`. There is no separate physical user, group, or service-principal table in the approved catalog.

Capacity placement is stored on `workspace_observation.capacity_id`. The approved `workspace_capacity_assignment` table remains DE-06D.

Restricted tables `model_expression`, `model_data_source`, and `semantic_model_definition_observation` are retained in local runtime storage and are not published. Their schema references and publication disposition are recorded in the table index.

Confidential identity, access, and structural tables are published here only because the source evidence is fictional. Physical directory separation is not enterprise access control.

## Reproduce

```text
python -m platform_intelligence --project . --runtime runtime/de05-samples transform-silver-v2 --bronze runtime/de05-samples --baseline kinfield-metadata-acquisition-1 --output runtime/silver-v2
python -m platform_intelligence --project . --runtime runtime/de05-samples publish-silver-samples --destination sample-data/silver
```

## Exploration

See [examples/exploration.sql](examples/exploration.sql) and [examples/sample-joins.sql](examples/sample-joins.sql).
