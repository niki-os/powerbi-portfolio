# API client and transport architecture

DE-03 introduces a shared communication path. Extractors still call `send(request) -> response`. Demonstration and enterprise execution share that client and the existing extraction strategies.

## Request and response

`ApiRequest` now carries method, URL, path, query, headers, body, source identifier, API family, correlation identifier, timeout, and token audience. Existing positional construction remains valid.

`ApiResponse` keeps original body bytes, status, and headers. It also records origin, correlation, elapsed time, and transport error information. Successful responses are not required to be JSON. Empty bodies are allowed.

These objects do not depend on a particular HTTP library.

## Responsibility boundaries

| Component | Responsibility |
| --- | --- |
| Source catalog | Endpoint, family, audience, eligibility, Preview restriction |
| API client | Resolve eligibility, construct authorization, validate destinations, execute transport, bounded token renewal |
| Authentication provider | Acquire, cache, invalidate, and renew audience-specific tokens |
| Transport provider | Deliver the request and return status, headers, and original bytes |
| Retry policy | Bounded retry of retryable GET failures and 429 responses. Scanner POST is not retried after 5xx |
| Extraction strategy | Pagination, scanner sequence, and Bronze persistence |
| Future ingestion orchestration | Discovery, fan-out, scheduling, and checkpoint recovery. DE-04 |

The client does not perform Silver or Gold transformations.

## Destination controls

Authenticated Microsoft requests are limited to:

- `api.powerbi.com` for Power BI
- `api.fabric.microsoft.com` for Fabric
- `graph.microsoft.com` for Graph

Continuation URLs are validated before they are followed. Loopback HTTP is allowed only for controlled enterprise-transport tests.

## Transport selection

Demonstration mode uses an in-process stateful simulator. That keeps the local demonstration credential-free and avoids a second HTTP server for ordinary extraction.

Enterprise HTTP uses `httpx` because it is maintained, supports explicit timeouts, TLS verification, connection reuse, and does not retry automatically. TLS verification cannot be disabled.

Local `http.server` endpoints are used only to test the HTTP transport.

## Origin metadata

| Origin | Meaning |
| --- | --- |
| `simulator` | Legacy smoke or Kinfield fixture replay |
| `simulated_api` | Tenant-state simulator |
| `enterprise_http` | HTTP transport |
| `historical_fixture` | Kinfield replay evidence origin field |
| supplementary intake | Original demonstration files, not Microsoft API responses |

Legacy fixture paths keep `origin: simulator` so existing tests and evidence-4 replay remain valid. New paths also record `evidence_origin`.
