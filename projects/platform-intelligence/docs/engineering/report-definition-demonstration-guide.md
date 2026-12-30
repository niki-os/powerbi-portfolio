# Report definition demonstration guide

Run these commands from `projects/platform-intelligence`. They use the fictional tenant-state simulator. They do not contact Microsoft.

## Enable acquisition

`config/report-definition-capabilities.json` is disabled by default. Pass `--enable-report-definitions` for a demonstration run, or set `"enabled": true` in that file. An empty allowlist means discovered inventory only.

## Initial acquisition

```text
python -m platform_intelligence generate-tenant-state --size small --output runtime/rd/tenant-state.json
python -m platform_intelligence ingest --mode full --profile core --enable-report-definitions --source powerbi.modified_workspaces --source powerbi.workspace_scanner --source fabric.report_definition --runtime runtime/rd
python -m platform_intelligence inspect-report-definitions --runtime runtime/rd
```

Without `--enable-report-definitions` or an enabled configuration file, `ingest` records the definition source as disabled and submits no Get Report Definition requests.

## Inspect fictional definitions

Original payloads are under `runtime/rd/bronze/fabric.report_definition/`. They can contain sensitive fictional values. Prefer coverage inspection and labeled manifests named `*-definition-inspection.json` under `runtime/rd/bronze/manifests/`. Those manifests record format, inspection status, checksum, and fingerprint. Page names, visual types, and field bindings remain in the original definition parts. Scenario E independently validates selected page and visual properties. Do not copy original payloads into Git or public documentation.

## Incremental, reconciliation, and targeted runs

```text
python -m platform_intelligence ingest --mode incremental --enable-report-definitions --source powerbi.modified_workspaces --source powerbi.workspace_scanner --source fabric.report_definition --runtime runtime/rd
python -m platform_intelligence ingest --mode reconciliation --enable-report-definitions --source powerbi.modified_workspaces --source powerbi.workspace_scanner --source fabric.report_definition --runtime runtime/rd
python -m platform_intelligence ingest --mode targeted --enable-report-definitions --resource <reportId> --source powerbi.modified_workspaces --source powerbi.workspace_scanner --source fabric.report_definition --runtime runtime/rd
```

## Interrupted operation recovery

```text
python -m platform_intelligence resume-ingest --runtime runtime/rd
```

Resume continues a persisted Fabric operation identifier. It does not submit a second Get Report Definition request for that operation. Interrupted recovery is demonstrated by scenario P in the validation suite. A resume of an already completed run does not recreate that interruption.

## Validation scenarios

```text
python -m platform_intelligence run-de041c-scenarios --output runtime/c
```
