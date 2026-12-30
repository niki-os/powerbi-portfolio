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

Current-state queries should use `current_workspace_inventory` and `current_artifact_inventory`. Observation history remains in `workspace_observation` and `artifact_observation_inventory`. The metadata baseline has 25 artifact identities and 81 artifact observation rows.
