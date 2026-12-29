# Ingestion contracts

## API-shaped responses

The simulator selects a fixture from the URL path. It does not expose fixture objects to the extractor. The extractor sees status, headers, and body bytes.

Activity Events follow `continuationUri` until `lastResultSet` is true or the URI is absent. A repeated continuation target is a partial extraction. Fabric workspaces and items follow `continuationToken`. Graph users follow `@odata.nextLink`. Refresh history, capacities, workspace users, gateways, license details, and subscribed SKUs have no continuation in the reviewed contracts, so the extractor stores one response.

The scanner request uses `getArtifactUsers=true` and `datasourceDetails=true`. Lineage, dataset schema, and dataset expressions are false in the smoke configuration. The result is stored whole. This phase does not interpret endorsement, sharing, or refresh outcomes.

## Supplementary files

A records file looks like this:

```json
{
  "source_id": "supplementary.incidents",
  "classification": "supplementary_operational",
  "contract": "original_demonstration",
  "records": []
}
```

A document file uses `document` instead of `records`. `source_id` and `classification` must match the registry. Required fields and types are declared on the source. An empty `records` array is a successful empty intake. A missing file is a failure. A file that fails validation is quarantined, and the original bytes are still stored. A mix of valid and invalid records is partial and is not a logical commit.

Expenditure amounts use `amount_demonstration_dollars`. They are not invoices or current retail prices.

## Manifest

Each run directory contains `manifest.json` with the run id, source, classification, strategy, configuration version, timestamps, observation window, snapshot id, extraction status, completeness, page and record counts, retry and throttle counts, error class, artifact paths and checksums, watermarks, and `logical_commit`.

`completeness_status` is `complete` only for a finished extraction that was committed or recognized as a duplicate. `origin` and `simulated` are framework fields.

## Simulator scenarios

| Scenario | Behavior |
| --- | --- |
| `success` | Fixture responses, including documented paging. |
| `empty` | Empty activity, Fabric, or Graph collection. |
| `repeated_token` | Activity continuation URL repeats. |
| `throttle_then_success` | First response is HTTP 429 with `Retry-After: 0`. |
| `transient_then_success` | First response is HTTP 500. |
| `permanent_failure` | HTTP 404, not retried. |
| `malformed` | HTTP 200 with invalid JSON. |
| `partial_page` | Activity fails after the first page. |
| `duplicate_records` | Repeats the first activity entity in the raw page. |
| `late_arrival` | Adds `evt-0403-late` on 2026-04-03. |
| `scan_failed` | Status moves from `NotStarted` to `Failed`. |
| `scan_timeout` | Status stays `Running` until `max_polls`. |
| `scan_result_failure` | Status reaches `Succeeded`, then the result request returns HTTP 500. |

Scenarios apply only where the test selects them. A gateway inventory is not treated as paginated or asynchronous just because another source is.

## Kinfield profile

`KinfieldTransport` reads `fixtures/kinfield/` by request URL and `observation_at`. It does not import the generator. Refresh responses are the latest 60 rows whose `startTime` is at or before `observation_at`. A missing activity file returns HTTP 404 with `EvidenceGap` rather than an empty collection. Recovered 15 Aug activity is stored under `fixtures/kinfield/recovery/` and is ingested by `recover-activity` after the original replay. The recovered extract keeps the original event timestamps. Its demonstration availability time is recorded separately from the extraction clock.

Validation-only files under `fixtures/validation/` are not part of that profile. Simulator fault scenarios such as HTTP 429 remain separate from both.

## Known limitations

- The simulator serves the smoke dates even though a live Activity Events call would reject dates outside the documented retention window.
- `Running` and `Failed` scan statuses are test states. Official status samples show `NotStarted` and `Succeeded`.
- Refresh history returns at most the latest 60 attempts as of the observation time. When more existed, the manifest records `source_coverage: truncated`. This phase does not calculate a KPI from that truncation.
- There is no live authentication, retry against Microsoft, or cloud storage.
- Scoring, semantic models, and reports are out of scope.
- Expected test outcomes are the fixture identifiers and counts written in the tests. The tests do not ask the extractor to produce their own expected values.
