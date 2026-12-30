# Catalog execution and cutover

## Registries

| Artifact | Role after DE-04 |
| --- | --- |
| `config/contracts/source-catalog-1.json` | DE-02 specification. Unchanged. |
| `config/contracts/source-catalog-2.json` | Authoritative executable acquisition registry for new ingestion runs |
| `config/sources.json` | Frozen historical compatibility artifact for evidence-4 replay and smoke commands |

New ingestion does not read `sources.json` for eligibility, routing, strategy, dependencies, or scheduling. `ingest.py` does not mention `sources.json`.

## Catalog-2 contents

Each source has an `execution` block with contract version, strategy, discovery role, fan-out, required parameters, checkpoint strategy, rate-limit policy, profiles, and completeness handling.

Path placeholders use the catalog convention: `{groupId}`, `{datasetId}`, `{workspaceId}`, `{reportId}`, `{id}`. G052 is resolved in the executable catalog. The legacy registry keeps its historical placeholder names so evidence-4 replay is unchanged.

## Validation

`validate-catalog` checks catalog-1, the legacy compatibility comparison, and catalog-2. Catalog-2 validation covers unique identifiers, strategy references, required parameters, placeholder consistency, dependency references, cycles, fan-out, checkpoint strategies, Preview restrictions, rate-limit policy references, unsupported sources, and API versus supplementary separation.

After DE-04.1D, catalog-2 contains 51 sources, including optional `fabric.report_definition` and `fabric.semantic_model_definition`. Catalog-1 remains 49 sources. The published portfolio data-source count remains 49 and is not changed by this engineering catalog update.

DE-05 dual-writes catalog-driven acquisition into the legacy Bronze layout and the versioned `bronze-v2` evidence store. Evidence-4 replay continues to use the legacy layout.

## Compatibility gate

The cutover gate required:

1. Catalog-2 validation
2. Catalog-driven Core ingestion without predefined resource identifiers
3. Historical replay remaining available
4. New ingestion not depending on the legacy registry

Those checks passed. The legacy registry remains available for historical reproduction. It is no longer the active registry for new ingestion runs.

## Compatibility implications

Evidence-4 replay, smoke `run`, and `recover-activity` still use the frozen registry. New `ingest` and `demo-ingest` commands use catalog-2. The two paths are intentionally separate.
