# Ingestion architecture

This phase loads a source registry, asks a transport for responses, and stores the original bytes. The only transport implemented here is a deterministic simulator. An authenticated HTTP transport could implement the same `send` method later. That transport is not implemented.

```mermaid
flowchart TD
    fixtures["Documented API-shaped fixtures"] --> simulator["API simulator"]
    simulator --> transport["API transport"]
    transport --> framework["Ingestion framework"]
    files["Supplementary demonstration files"] --> intake["Supplementary file intake"]
    framework --> bronze["Bronze storage"]
    intake --> bronze
    bronze --> manifests["Manifests and checkpoints"]
    bronze --> logs["Execution and quality logs"]
```

## Responsibilities

| Module | Responsibility |
| --- | --- |
| `config.py` | Load and validate `config/sources.json` and `config/ingestion.json`. |
| `simulator.py` | Return fixture responses and deterministic faults. |
| `retry.py` | Classify status codes and apply bounded backoff. |
| `extract.py` | Pagination, daily incremental windows, and the scanner workflow. |
| `supplementary.py` | Validate and copy original demonstration files. |
| `bronze.py` | Atomic writes of payloads, sidecars, and manifests. |
| `checkpoints.py` | Logical commits and watermarks. |
| `logbook.py` | JSONL events labeled as simulator output. |
| `runner.py` | One source or a group, then the manifest. |
| `cli.py` | Local commands and exit codes. |

Connectors are source definitions plus a strategy. Shared pagination and retry code is not copied per source. The scanner workflow is separate because it submits work, polls, and then reads a result.

## Strategies

`snapshot_paginated` reads the current response, following `continuationToken` or `@odata.nextLink` when the source declares that behavior. Sources with pagination `none` stop after the first response.

`incremental_daily` is used for Activity Events. Each request covers one UTC day. The committed watermark is the inclusive end date of a fully successful window. The next run re-reads the watermark day because `overlap_days` is 1. A day that fails stops the window. The watermark stays where it was.

`async_scan` reads modified workspace ids, submits up to 100 ids, polls `scanStatus`, and reads `scanResult` only after `Succeeded`. `NotStarted` and `Running` continue until `max_polls`. Any other status is a failure. Polling does not continue without a limit. The demonstration poll interval is 0 seconds. A live scanner is documented to need longer waits. This project does not wait on that schedule.

`supplementary_records` and `supplementary_document` copy a local JSON file and validate its contract.

## Bronze layout

```text
runtime/bronze/{source_id}/{period}/{run_id}/payload-0001.json
runtime/bronze/{source_id}/{period}/{run_id}/payload-0001.meta.json
runtime/bronze/{source_id}/{period}/{run_id}/manifest.json
runtime/checkpoints/{source_id}.json
runtime/logs/{run_id}.jsonl
```

`period` is `snapshot` for inventories and scans. Incremental activity uses `{start}_{end}`. Supplementary files use an expenditure period, a document version, or `supplementary`.

Payload files are the response bytes. Metadata sidecars hold the run id, status code, and the simulator label. Manifest fields such as `logical_commit` are framework metadata, not API properties.

Writes use a temporary file and `os.replace`. A source is complete only when its required payloads and manifest exist and the logical checkpoint accepts the run.

Previous run directories are left in place. A new run id creates a new directory.

## Retry

Retryable statuses are 429, 500, 502, 503, and 504. The default is 3 attempts. Delay doubles from `base_delay_seconds` and is capped by `max_delay_seconds`. A `Retry-After` header replaces the computed delay and is still capped. Status 400, 401, 403, and 404 are permanent and are not retried. Invalid JSON on a 200 response is `invalid_response`. A missing supplementary file is `missing_supplementary`.

The smoke configuration uses a base delay of 0 so tests do not sleep. `RecordingSleeper` records requested delays without waiting.

## Checkpoints and idempotency

A logical commit stores the observation window, or the supplementary checksum, plus the payload SHA-256. The watermark moves only when that commit is new and the extraction proposed a watermark.

The same window and the same payload hash produce `logical_commit = duplicate`. The physical run is kept. Downstream processing should read logical commits, not every attempt directory.

A different payload for the same window is a new snapshot. It does not move an activity watermark past the window end.

Failed, partial, timed-out, and quarantined runs do not change the committed watermark and do not add a logical commit.

This phase does not deduplicate business records inside a payload. A duplicate activity id in the raw response stays in Bronze.

## Logs

Every JSONL record has `origin: simulator` and a note that the event is not a Microsoft tenant observation. Simulated 429 responses are faults, not tenant throttling history.

## Full-history replay

`replay` asks the same framework to extract every weekly and assessment snapshot, then each activity month. The extraction clock is 16 Dec 2026. `observation_at` is the source snapshot or window end. Those timestamps are different fields. `extracted_at` is the clock time.

The August activity gap is not requested, so it is not stored as an empty day. Refresh extracts keep the latest 60 attempts as of `observation_at`. When more existed, `source_coverage` is `truncated` while `completeness_status` can still be `complete`. Ingestion success and source coverage are separate fields.

An incremental rerun does not walk the historical dates again. It uses the committed watermark and the configured overlap.

## Failure recovery

Run the source again after a failed attempt. The new attempt writes a new run directory. If it completes, the checkpoint advances. The failed directory remains for audit. Re-running the same successful payload does not add a second logical commit.

## Analytical rebuild

Silver and Gold are rebuilt from Bronze. The reader verifies artifact checksums and keeps complete extractions. Request identity comes from the execution log because some payloads omit the workspace, model, or user id. Silver writes normalized Parquet tables. Gold writes dimensions, facts, bridges, and the 22 KPI actuals. Scoring is not part of this rebuild. See `docs/analytical-model.md`.
