# Fictional Bronze evidence samples

These files are representative fictional evidence from an actual acquisition run. They are not a live Microsoft tenant extract, and they are not the official `kinfield-evidence-4` analytical baseline.

The sample set comes from `kinfield-metadata-acquisition-1`:

- Tenant state: `kinfield-tenant-state-5`
- Catalog: `source-catalog-2`
- Seed: `20261229`
- Evaluation time: `2026-12-15T12:00:00Z`

`kinfield-evidence-4` remains a separate historical analytical baseline. These samples do not replace it.

## How to browse

Start with the [source index](source-index.csv) and the [publication manifest](sample-manifest.json).

| What you want | File |
| --- | --- |
| Workspace inventory | [metadata-acquisition/powerbi.modified_workspaces/original-response.json](metadata-acquisition/powerbi.modified_workspaces/original-response.json) |
| Scanner result | [metadata-acquisition/powerbi.workspace_scanner/original-response.json](metadata-acquisition/powerbi.workspace_scanner/original-response.json) |
| Activity events | [operational-evidence/powerbi.activity_events/derived-response-without-continuation.json](operational-evidence/powerbi.activity_events/derived-response-without-continuation.json) |
| Sales Performance PBIR response | [metadata-acquisition/definitions/fabric.report_definition/PBIR/original-response.json](metadata-acquisition/definitions/fabric.report_definition/PBIR/original-response.json) |
| Shared model TMDL response | [metadata-acquisition/definitions/fabric.semantic_model_definition/TMDL/original-response.json](metadata-acquisition/definitions/fabric.semantic_model_definition/TMDL/original-response.json) |
| Shared model TMSL response | [metadata-acquisition/definitions/fabric.semantic_model_definition/TMSL/original-response.json](metadata-acquisition/definitions/fabric.semantic_model_definition/TMSL/original-response.json) |
| PBIR-Legacy response | [metadata-acquisition/definitions/fabric.report_definition/PBIR-Legacy/original-response.json](metadata-acquisition/definitions/fabric.report_definition/PBIR-Legacy/original-response.json) |
| Decoded PBIR page | [inspection/fabric.report_definition/PBIR/definition/pages/salespage000000000001/page.json](inspection/fabric.report_definition/PBIR/definition/pages/salespage000000000001/page.json) |
| Decoded TMDL Sales table | [inspection/fabric.semantic_model_definition/TMDL/definition/tables/Sales.tmdl](inspection/fabric.semantic_model_definition/TMDL/definition/tables/Sales.tmdl) |
| Cross-workspace report | [metadata-acquisition/definitions/cross-workspace-report/original-response.json](metadata-acquisition/definitions/cross-workspace-report/original-response.json) |
| Unauthorized outcome | [acquisition-context/completeness/unauthorized/observation.json](acquisition-context/completeness/unauthorized/observation.json) |
| Workspace observation | [metadata-acquisition/powerbi.modified_workspaces/observation.json](metadata-acquisition/powerbi.modified_workspaces/observation.json) |

## Evidence chain

The Sales Performance example can be followed without running Python:

1. Workspace `3152c861-3637-3245-b441-7dcc35ff534e` appears in the workspace and Scanner samples.
2. Report `ec6c7718-2445-b9e6-1172-c328b7acc143` is Sales Performance.
3. Decoded page `salespage000000000001` contains visual `cardrevenue000000001`.
4. That visual binds measure `Sales.Revenue`.
5. Shared semantic model `a16f2a97-234f-0c76-a330-baca31659b4d` contains `measure Revenue = SUM(Sales[Amount])` and column `Sales[Amount]`.

The page-to-visual-to-measure match is a validation association. It is not a production dependency graph.

The Operational Performance report `8c3a31a8-d63c-6c55-53f0-0cc6a5c14030` lives in workspace `c7b24231-a67a-37f8-b7ae-73792043a613` and binds the shared model in workspace 1. That cross-workspace association is also validation-only.

## Original and derived files

- `original-response.json` files are the acquired bytes.
- `derived-response-without-continuation.json` files are publication copies. Continuation fields were removed so repository samples do not expose continuation tokens. The source index keeps the original checksum.
- Files under `inspection/` are decoded from original definition responses. They are labeled `derived_inspection`.
- Observation files are sanitized acquisition records. Authorization headers are redacted.

## Completeness

Successful samples are not the only outcomes. The completeness folder includes unauthorized, pending, and failed observations. A pending submission is not a completed definition acquisition.

Sources that were not acquired in this demonstration run are listed in the source index as `not_sampled`. That includes deferred, proposed, optional, and unsupported catalog sources such as Get Gateways, license details, capacity telemetry, and employment status.

## What is not here

Full runtime evidence stays unpublished. The existing `sample-data/*.csv` files are Power BI export tables from the analytical baseline. They are a different dataset.

## Reproduce

From `projects/platform-intelligence`:

```text
python validation/generate_de05_samples.py . runtime/de05-samples sample-data/bronze
python -m platform_intelligence --project . --runtime runtime/de05-samples verify-bronze-samples --destination sample-data/bronze
```

The exporter reads persisted Bronze evidence. It rejects enterprise HTTP origins, unknown origins, and credential material.

Observation timestamps in this sample set use the fixed evaluation time `2026-12-15T12:00:00Z`. A later export can change observation identifiers if acquisition configuration changes.
