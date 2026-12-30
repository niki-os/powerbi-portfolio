# Silver v2 demonstration guide

Run from `projects/platform-intelligence`.

```text
python -m platform_intelligence --project . validate-silver-contracts
python -m platform_intelligence --project . --runtime runtime/de05-samples plan-silver-v2 --bronze runtime/de05-samples --baseline kinfield-metadata-acquisition-1
python -m platform_intelligence --project . --runtime runtime/de05-samples transform-silver-v2 --bronze runtime/de05-samples --baseline kinfield-metadata-acquisition-1 --output runtime/silver-v2
python -m platform_intelligence --project . query-silver-v2 --sql "SELECT * FROM current_workspace_inventory"
python -m platform_intelligence --project . publish-silver-samples --destination sample-data/silver
```

These commands do not contact Microsoft endpoints. They read persisted fictional Bronze evidence.
