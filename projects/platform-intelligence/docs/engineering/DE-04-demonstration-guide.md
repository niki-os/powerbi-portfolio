# DE-04 demonstration guide

Run these commands from `projects/platform-intelligence`.

```text
python -m platform_intelligence validate-catalog
python -m platform_intelligence generate-tenant-state --size demo
python -m platform_intelligence inspect-sources
python -m platform_intelligence inspect-dependencies
python -m platform_intelligence plan-ingest --profile core --size demo
python -m platform_intelligence demo-ingest --profile core --size demo --runtime %TEMP%\de04-core
python -m platform_intelligence ingest --mode incremental --profile core --runtime %TEMP%\de04-core
python -m platform_intelligence ingest --mode full --profile extended --size demo --runtime %TEMP%\de04-extended
python -m platform_intelligence inspect-run --runtime %TEMP%\de04-core
python -m platform_intelligence inspect-completeness --runtime %TEMP%\de04-core
python -m platform_intelligence inspect-checkpoints --runtime %TEMP%\de04-core
python -m platform_intelligence resume-ingest --runtime %TEMP%\de04-core
python -m platform_intelligence retry-failed --runtime %TEMP%\de04-core
python -m platform_intelligence run-de04-scenarios
python -m platform_intelligence replay --runtime %TEMP%\kinfield-bronze-v2
```

`demo-ingest` generates fictional tenant state, discovers resources through the simulator, and executes the selected profile. It does not require a resource identifier list, Microsoft tenant, service principal, or cloud storage.

## Observed Core demonstration

Scenario A Core run:

- Discovered workspaces: 6
- Requests: 66
- Tasks: 51
- Status: `partial_success`
- Unauthorized restricted tasks: 10

## Recovery example

Scenario F interrupted Graph user pagination after the first committed page. The checkpoint remained unset. Resume completed the source and advanced the checkpoint to `2026-12-15T12:00:00Z`.

## Historical baseline

Evidence-4 replay remains available through `replay` and `recover-activity`. The new tenant-state pipeline is not required to reproduce the December official score `71.64272297979521`.
