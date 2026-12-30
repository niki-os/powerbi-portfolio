# Source contract catalog

`source-catalog-1.json` is the DE-02 acquisition specification.

`source-catalog-2.json` is the DE-04 authoritative executable acquisition registry for new ingestion runs.

`config/contracts/silver/` contains the proposed DE-06A Silver logical contracts. Those contracts are not approved implementation schemas until the project owner reviews DE-06A.

`config/sources.json` is a frozen historical compatibility artifact for evidence-4 replay and smoke commands. New catalog-driven ingestion does not use it as the active registry.

Validation:

```text
python -m platform_intelligence validate-catalog
```

Focused tests: `tests/unit/test_source_contracts.py` and `tests/unit/test_ingestion.py`.

Credentials and secrets are not stored in these catalogs. Environment overlays, organization policy, runtime checkpoints, and secrets remain separate configuration classes.

Path placeholders in catalog-2 use the catalog convention, for example `{groupId}`.
