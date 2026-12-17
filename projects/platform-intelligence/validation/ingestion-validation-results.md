# Ingestion validation results

Executed on 17 December 2026 with the project virtual environment and Python 3.12.10.

Command:

```text
python -m pytest -q --tb=line
```

Result:

| Outcome | Count |
| --- | --- |
| Executed | 38 |
| Passed | 38 |
| Failed | 0 |
| Skipped | 0 |
| Unexecuted | 0 |

`pytest --collect-only -q` collected the same 38 tests. No test was deselected.

The expected activity ids, workspace names, and record counts in the tests are written in the test modules from the committed fixtures. They are not produced by calling the extractor to invent the assertion.

Covered behavior:

- Valid, missing, invalid, and duplicate configuration.
- Single-page, multi-page, empty, repeated continuation, partial, and malformed extraction.
- Scanner success, failed status, polling timeout, and result retrieval failure.
- Throttle recovery, Retry-After capping, transient recovery, retry exhaustion, and non-retryable failure.
- Bronze checksums, relative paths, and retained failed attempts.
- Watermark advance on a complete window, no advance on partial extraction, overlap re-read of the watermark day, late-arriving activity preserved as a new snapshot, and duplicate logical commit for an identical rerun.
- Supplementary success, missing file, empty file, invalid schema, partial quarantine, duplicate intake, and demonstration-dollar labeling.
- Smoke group of all 26 sources, plus CLI success and failure exit codes.

A local CLI run after the tests produced these simulator summaries:

```text
powerbi.activity_events: status=succeeded completeness=complete pages=3 records=3 retries=0 throttles=0 logical=committed watermark None -> 2026-04-03
powerbi.workspace_scanner: status=succeeded completeness=complete pages=5 records=2 retries=0 throttles=0 logical=committed
supplementary.ownership_registry: status=succeeded completeness=complete pages=1 records=1 retries=0 throttles=0 logical=committed watermark None -> None
powerbi.capacities: status=succeeded completeness=complete pages=1 records=1 retries=1 throttles=1 logical=committed
powerbi.activity_events: status=partial completeness=incomplete pages=2 records=1 retries=2 throttles=0 logical=not_committed watermark None -> None
```

The partial activity command exited 1. Those runs wrote under `runtime/`, which is gitignored. The capacity throttle line is a simulator fault, not a tenant observation.
