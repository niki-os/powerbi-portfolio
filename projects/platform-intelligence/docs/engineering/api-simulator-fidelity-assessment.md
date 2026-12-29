# API simulator fidelity assessment

Documentation access date for Microsoft contracts: 29 December 2026.

This assessment compares the current demonstration transports with documented endpoint behavior. It is not a live tenant test. Related documents: [API source contract register](api-source-contract-register.md), [target architecture](target-architecture.md).

## Current architecture

Two in-process transports implement `send(request) -> response`:

| Transport | Module | Role |
| --- | --- | --- |
| `SimulatedTransport` | `src/platform_intelligence/simulator.py` | Smoke fixtures and named fault scenarios |
| `KinfieldTransport` | `src/platform_intelligence/kinfield_transport.py` | Historical Kinfield fixtures selected by URL and `observation_at` |

The extractor never imports fixture objects. It sees status, headers, and body bytes. That is a useful transport boundary. It is not an HTTP boundary. There is no listener, no request header handling, and no authentication challenge.

The generator writes API-shaped files under `fixtures/kinfield/api/`. The transports read those files. Ingestion then persists the returned bytes to Bronze. The demonstration path is therefore:

```text
generator -> API-shaped fixture files -> in-process transport -> extractor -> Bronze
```

The target path is:

```text
fictional tenant state -> contract-faithful endpoint simulator -> shared ingestion engine -> Bronze
```

## What is already faithful enough to retain

The extractor, not the simulator, already performs several documented workflows:

- Activity Events: one UTC day per request, `startDateTime` / `endDateTime` quoting, continuation following, repeated-continuation detection.
- Fabric workspaces and items: `continuationToken` pagination.
- Graph users: `@odata.nextLink` pagination.
- Scanner: modified-workspace discovery, POST submit with workspace id batches of 100, status polling, result retrieval only after `Succeeded`.
- Retry: 429 and selected 5xx, `Retry-After` handling, permanent 4xx.

Kinfield replay also fans out workspace access, Fabric items, refresh history, and license details. Those workflows belong in the shared engine. They should not remain unique to `replay.py`.

## Fidelity matrix

Status values: implemented, partial, absent, or not applicable to the documented contract.

| Behavior | Smoke simulator | Kinfield transport | Notes |
| --- | --- | --- | --- |
| HTTP method | Partial | Partial | `ApiRequest.method` is stored. Routing uses URL path. POST body is ignored |
| Endpoint path | Partial | Partial | Known paths are recognized. Unknown paths return 404 `NoSimulatedRoute` |
| Query parameters | Partial | Partial | Activity day and continuation tokens are read. Scanner query flags are ignored. `$top` is ignored |
| Request headers | Absent | Absent | No `Authorization`, `Content-Type`, or `ConsistencyLevel` handling |
| Request body validation | Absent | Absent | Scanner submit does not require `workspaces` or enforce 1 to 100 ids |
| Response status codes | Partial | Partial | 200, 202, 404, 429, 500 are used. Documented 400/401/403 are not produced as contract behavior |
| Response headers | Partial | Partial | Fault scenario can emit `Retry-After`. Normal responses have empty headers. Scanner `Location` is absent |
| Response body structures | Partial | Partial | Collection envelopes are present. Optional documented attributes are often omitted |
| Nested objects | Partial | Partial | Scanner results include workspaces, reports, datasets, and users. Many documented nested objects are absent |
| Pagination tokens | Partial | Partial | Smoke and Kinfield page. Tokens are demonstration values such as `page-2` |
| Continuation URLs | Partial | Partial | Activity pages include `continuationUri`. Extractor follows the URI |
| Batch requests | Partial | Partial | Extractor batches scanner ids. Simulator does not check the batch |
| Async submit | Partial | Partial | Returns 202 and a scan id from the fixture |
| Status polling | Partial | Partial | Returns `NotStarted` then `Succeeded`, or injected `Failed` / `Running` |
| Incremental parameters | Absent | Absent | `modifiedSince` is not applied. Activity retention window is not enforced |
| Empty result sets | Implemented | Partial | Smoke `empty` scenario. Kinfield missing activity day returns 404 `EvidenceGap` |
| Optional attributes | Partial | Partial | Fixtures omit many documented optional fields |
| Null values | Partial | Partial | Some continuation fields are null. Systematic null/missing matrices are absent |
| Missing attributes | Partial | Partial | Activity events omit many documented properties such as `OrganizationId` |
| API-specific errors | Absent | Partial | Kinfield uses `EvidenceGap` and `ContinuationNotFound`, which are demonstration codes |
| Throttling | Partial | Partial | Scenario `throttle_then_success` returns 429 on the first attempt of any route |
| Retry-After | Partial | Partial | Scenario uses `Retry-After: 0` |
| Authentication failures | Absent | Absent | No 401 path |
| Authorization failures | Absent | Absent | No 403 path |
| Network failures | Absent | Absent | `TransportError` exists in retry code and is untested against the simulator |
| Timeouts | Absent | Absent | No request timeout behavior |
| Partial extraction | Partial | Partial | `partial_page` fails the second activity page |
| Duplicate responses | Partial | Partial | `duplicate_records` repeats an activity entity |
| Expired continuation tokens | Absent | Partial | Kinfield invalid page index returns 404 |
| Schema evolution | Absent | Absent | No versioned response variants |

## Scanner workflow fidelity

The extractor sequence in `extract.run_scanner` matches the documented logical order:

1. Discover workspaces.
2. Construct a scan request.
3. Submit the scan.
4. Receive a scan id.
5. Poll status.
6. Continue on `NotStarted` or `Running`.
7. Read the result after `Succeeded`.
8. Persist payloads.
9. Commit only after a complete extraction.

The Kinfield transport does not complete that contract:

- `POST getInfo` ignores the submitted workspace list and returns the snapshot's prebuilt scan id.
- `GET scanStatus/{id}` ignores whether the id was issued, except as a poll-counter key.
- `GET scanResult/{id}` returns the entire day's scan result, not the submitted subset.
- Status polling is independent of tenant state. Success is a counter, not a scan job.

Smoke scanning has the same limitation. `SimulatedTransport._scan_status` uses a poll counter. The result fixture is static.

A contract-faithful scanner simulator must bind submit, status, and result to one scan job derived from tenant state and the submitted workspace ids.

## Convenience attributes and demonstration contracts

| Attribute or behavior | Where | Assessment |
| --- | --- | --- |
| `lastResultSet` | Smoke and Kinfield activity pages | Not listed on the reviewed Activity Events response definition. Extractor can stop on missing `continuationUri` |
| `EvidenceGap` 404 | Kinfield missing activity day | Demonstration behavior. A live API would not use this code for a date outside retention. Live retention failure should be simulated separately |
| `Running` / `Failed` scan status | Simulator scenarios | Test states. Official samples show `NotStarted` and `Succeeded` |
| Fixture wrapper `days` / `pages` | Fixture files | Acceptable as storage. The HTTP response body must not expose the wrapper. Current transports already unwrap pages |
| Undated `api/licenses.json` | Kinfield | License extracts do not change with `observation_at` |

## Bypass assessment

| Pathway | Present? | Evidence |
| --- | --- | --- |
| Generated data written directly to Bronze | No for the canonical path | Replay calls `execute_source` |
| Endpoint extraction bypassed | No for API sources | Extractor issues requests through `send` |
| Pagination bypassed | No when fixtures contain multiple pages | Activity, Fabric, and Graph paging are exercised |
| Async operations bypassed | No | Scanner poll loop runs |
| Authentication abstraction bypassed | Yes | No authentication layer exists |
| Silver or Gold injected without ingestion | No for the documented rebuild path | Silver reads Bronze |
| Undocumented convenience attributes | Yes | `lastResultSet` |
| Simulator-specific response structures | Partial | Extractor expects documented envelopes. Transports unwrap fixture wrappers |
| Hardcoded Kinfield assumptions in shared processing | Yes | Silver activity coverage dates `2026-04-01` to `2026-12-15`. Gold `DimOrganization` is Kinfield. Replay clock is 16 Dec 2026 |

Direct fixture construction remains appropriate for isolated unit tests. End-to-end ingestion validation should go through the simulator and extractor.

## Recommended simulator architecture

Use a hybrid that stays local and credential-free:

1. **Fictional tenant state store.** Deterministic, versioned, queryable state for workspaces, items, identities, permissions, activity, refreshes, capacities, and gateways. This replaces "one JSON file per URL per day" as the source of truth.
2. **In-process contract simulator.** Default demonstration transport. Implements documented routes, request validation, pagination, async jobs, and error contracts against tenant state. No network and no local HTTP server are required.
3. **Optional local HTTP adapter.** Same simulator behind a loopback HTTP server, used only when HTTP serialization, headers, or client libraries need testing. Do not require this adapter for ordinary demonstration runs.
4. **Recorded fixtures.** Keep small contract fixtures for unit tests and documentation examples. Do not use recorded Microsoft sample tenants.
5. **Fault injection profile.** Separate from normal contract behavior. Inject 401, 403, 429, 5xx, timeouts, malformed JSON, and expired tokens without changing the happy-path contract.

Enterprise execution replaces the simulator transport with an HTTP transport. The extractor, Bronze writer, and checkpoint logic stay shared.

### Tenant state requirements

The state store should support historical inventory, create/delete/rename, ownership and permission changes, report-to-model rebinding, consumption, maintenance, refresh history, capacity changes, identity changes, delayed evidence, backfill, and missing evidence. Generation must remain deterministic and versioned. `kinfield-evidence-4` and earlier manifests should remain reproducible.

### Why not a mandatory local HTTP server

An HTTP server would prove client serialization. It would also add process management, ports, and teardown without improving Bronze correctness. The project currently has no HTTP client dependency. Keep the default simulator in-process. Add the HTTP adapter when the enterprise transport exists and needs a local peer.

## Demonstration versus enterprise

| Concern | Demonstration | Enterprise |
| --- | --- | --- |
| Tenant state | Fictional Kinfield store | Live Microsoft APIs |
| Transport | In-process simulator, optional loopback HTTP | HTTPS client |
| Auth | Simulated token provider that can emit 401/403 | Service principal token provider per API audience |
| Failures | Injected | Real service behavior, still handled by the same retry policy |
| Evidence origin label | `simulated` | `live` or equivalent, never hardcoded as simulator |

## Validation still required after redesign

- Contract tests per route: method, path, required query, body schema, status, envelope.
- Scanner job tests: subset scans, unknown scan id, expired result, failed scan.
- Pagination tests with documented token placement.
- Retention tests for Activity Events and `modifiedSince`.
- Auth tests with a simulated token provider.
- Fault injection tests that do not leak into default success runs.

Live tenant validation remains out of current scope and is listed in [enterprise-transferability-assessment.md](enterprise-transferability-assessment.md).
