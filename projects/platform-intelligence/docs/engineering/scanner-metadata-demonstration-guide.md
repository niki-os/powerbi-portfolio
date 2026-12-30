# Scanner metadata demonstration guide

Run these commands from `projects/platform-intelligence`. They use the fictional tenant-state simulator. They do not contact Microsoft.

## Configure flags

Edit `config/scanner-capabilities.json`. All five capabilities default to `true`. Set a capability to `false` to disable it. `dataset_expressions` cannot be `true` when `dataset_schema` is `false`.

## Acquire detailed metadata

```text
python -m platform_intelligence generate-tenant-state --size demo --output runtime/scanner-demo/tenant-state.json
python -m platform_intelligence ingest --mode full --profile core --source powerbi.modified_workspaces --source powerbi.workspace_scanner --runtime runtime/scanner-demo
```

`ingest` reads `tenant-state.json` from the selected runtime directory and generates current `kinfield-tenant-state-5` state when that file is absent.

## Inspect outcomes

```text
python -m platform_intelligence inspect-run --runtime runtime/scanner-demo
python -m platform_intelligence inspect-completeness --runtime runtime/scanner-demo
python -m platform_intelligence inspect-scanner-coverage --runtime runtime/scanner-demo
python -m platform_intelligence inspect-checkpoints --runtime runtime/scanner-demo
```

Coverage output includes effective flags, the capability fingerprint, workspace counts, and model-level schema and expression classifications.

## Inspect preserved evidence safely

Original payloads are under `runtime/scanner-demo/bronze/`. They can contain expression and connection text. Do not copy them into Git, logs, or public documentation. Prefer `inspect-scanner-coverage` for ordinary review.

## Incremental acquisition and recovery

```text
python -m platform_intelligence ingest --mode incremental --source powerbi.modified_workspaces --source powerbi.workspace_scanner --runtime runtime/scanner-demo
python -m platform_intelligence resume-ingest --runtime runtime/scanner-demo
```

Resume uses the persisted scan identifier and original flags.

## Validation scenarios

```text
python -m platform_intelligence run-de041b-scenarios --output runtime/de041b-scenarios
```

Use a short output path. Long Windows runtime paths can exceed the local path limit.
