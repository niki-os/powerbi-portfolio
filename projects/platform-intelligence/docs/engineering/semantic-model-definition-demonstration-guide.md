# Semantic model definition demonstration guide

Run commands from `projects/platform-intelligence` with `PYTHONPATH=src`.

## Enable acquisition

```text
python -m platform_intelligence ingest --enable-semantic-model-definitions --source powerbi.modified_workspaces --source powerbi.workspace_scanner --source fabric.semantic_model_definition
```

The capability remains disabled unless `--enable-semantic-model-definitions` is passed or the capability file is enabled.

## Inspect coverage

```text
python -m platform_intelligence inspect-semantic-model-definitions
python -m platform_intelligence inspect-metadata-acquisition
```

## Initial, incremental, reconciliation, and targeted runs

```text
python -m platform_intelligence ingest --enable-semantic-model-definitions --mode full --source powerbi.modified_workspaces --source powerbi.workspace_scanner --source fabric.semantic_model_definition
python -m platform_intelligence ingest --enable-semantic-model-definitions --mode incremental --source powerbi.modified_workspaces --source powerbi.workspace_scanner --source fabric.semantic_model_definition
python -m platform_intelligence ingest --enable-semantic-model-definitions --mode reconciliation --source powerbi.modified_workspaces --source powerbi.workspace_scanner --source fabric.semantic_model_definition
python -m platform_intelligence ingest --enable-semantic-model-definitions --mode targeted --resource <semanticModelId> --source powerbi.modified_workspaces --source powerbi.workspace_scanner --source fabric.semantic_model_definition
```

## Interrupted operation

Use the scenario suite. Scenario U interrupts after operation acceptance and resumes the original operation.

```text
python -m platform_intelligence resume-ingest
```

## Scenarios

```text
python -m platform_intelligence run-de041d-scenarios --output runtime/d
```

Original payloads remain under the runtime Bronze directory and are gitignored. Do not commit unrestricted runtime payloads.

## Report definitions remain independent

```text
python -m platform_intelligence ingest --enable-report-definitions --source powerbi.modified_workspaces --source powerbi.workspace_scanner --source fabric.report_definition
```
