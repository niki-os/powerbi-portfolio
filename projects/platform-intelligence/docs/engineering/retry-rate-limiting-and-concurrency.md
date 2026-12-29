# Retry, rate limiting, and concurrency

## Retry

Retries remain bounded. Authorization failures are not retried as throttling. Non-idempotent POST requests are not retried on 5xx. HTTP 429 honors `Retry-After`. Retry policy now also supports maximum elapsed duration and optional jitter. Tests inject clocks and sleepers.

Scenario I injected one HTTP 429 with `Retry-After: 2`. The engine slept, retried, completed the capacity acquisition, and advanced the checkpoint.

## Rate limiting

DE-04 uses a local sliding-window limiter keyed by catalog rate-limit policy. Documented Microsoft limits are recorded separately from framework safety defaults. Graph throttling uses a conservative framework default because Microsoft does not publish one universal Graph limit.

Documented policies, accessed 2026-12-29:

| Policy | Limit | Source |
| --- | --- | --- |
| Modified workspaces | 30 / hour | Power BI Get Modified Workspaces |
| Activity events | 200 / hour | Power BI Get Activity Events |
| Scanner | 500 / hour | Power BI workspace scan APIs |
| Admin group users | 200 / hour | Power BI Get Group Users as Admin |
| Fabric admin workspaces | 200 / hour | Fabric List Workspaces |
| Fabric items | 500 / minute | Fabric List Items |
| Tenant settings | 25 / minute | Fabric List Tenant Settings |

Concurrent tasks that share a policy share one limiter. `Retry-After` applies a shared cooldown. There is no distributed limiter. Multi-worker enterprise coordination remains future work.

## Concurrency

Default demonstration execution is single-worker. Bounded concurrency is configurable. Scenario Q compared one worker and three workers on the fictional tenant. Both discovered 8 users. Sequential duration was 0.379 seconds. Concurrent duration was 0.197 seconds. These measurements are not enterprise-scale benchmarks.
