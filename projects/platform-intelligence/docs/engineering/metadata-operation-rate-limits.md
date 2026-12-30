# Metadata operation rate limits

Research date: 30 December 2026.

## Authoritative service limits

| API | Documented limit | Source |
| --- | --- | --- |
| Get Report Definition | 200 calls/min API limit; 500 calls/min platform quota | Get Report Definition |
| Get Semantic Model Definition | 200 calls/min API limit; 500 calls/min platform quota | Get Semantic Model Definition |
| Get Operation State | 500 calls/min unified quota and API limit | Get Operation State |
| Get Operation Result | 500 calls/min unified quota and API limit | Get Operation Result |

HTTP 429 responses document a `Retry-After` header in seconds.

## Operation-specific policies

- Definition POST uses `fabric.report_definition` or `fabric.semantic_model_definition` at 200 calls per minute.
- Operation status and result GET requests use `fabric.long_running_operations` at 500 calls per minute.

## Framework defaults

Concurrency was not increased because a documented maximum permits it. Distributed rate limiting was not introduced. Framework defaults remain conservative where Microsoft limits are undocumented.

## Retry-After behavior

429 responses honor `Retry-After`. Scenario W injected one 429 on operation polling with `Retry-After: 0` and recovered.

## Polling

Polling remains bounded. A succeeded status is not acquisition success until the result is retrieved and preserved.

## Shared limits

Definition submission and operation polling use separate local buckets. Shared platform quota interaction across API families is not simulated as a tenant-wide Microsoft quota service.

## Validation

Scenario V confirmed both definition and long-running operation policies were selected. Scenario W confirmed throttling recovery.

## Remaining uncertainty

Live tenant throttling, tenant-specific quotas, and identity-specific quotas were not validated. The simulator uses `Retry-After: 0` for accepted operations. That value is a simulator convention.
