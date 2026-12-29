# Source contract catalog

`source-catalog-1.json` is the DE-02 acquisition specification.

`config/sources.json` remains the executable registry for the current demonstration pipeline. The catalog does not replace that file in DE-02.

Validation:

```text
python -c "from pathlib import Path; from platform_intelligence.source_contracts import validate_project_catalog; print(validate_project_catalog(Path('.')))"
```

Focused tests: `tests/unit/test_source_contracts.py`.

Credentials and secrets are not stored in this catalog. Environment overlays, organization policy, runtime checkpoints, and secrets remain separate configuration classes.

Later phases may make this catalog the authoritative registry after the ingestion engine can execute the proposed sources. Until then, a source marked `current_executable` must match `config/sources.json`.
