# Ingestion engine architecture

The DE-04 engine is local-first. It does not use a message broker, distributed scheduler, or cloud orchestration service.

## Responsibilities

| Component | Responsibility |
| --- | --- |
| Source catalog | What must execute, eligibility, dependencies, fan-out, checkpoints, and rate-limit policy references |
| Profiles | Which optional sources are enabled |
| Planner | Enabled, eligible, due, blocked, and pending-discovery tasks |
| Discovery | Root inventory through the shared API client |
| Fan-out | Dependent tasks from discovered identifiers |
| Strategies | How a source is requested, paged, polled, persisted, and checkpointed |
| Execution engine | Rate limiting, concurrency, retry, isolation, recovery, and completeness |
| Bronze and checkpoints | Original responses, manifests, and logical commit records |

## Planning

`plan-ingest` reports ready root tasks and `pending_discovery` dependent tasks. It does not invent resource identifiers that have not been discovered.

Supported modes: full, incremental, targeted source, targeted resource, backfill, reconciliation, resume, and retry of failed tasks.

## Execution

Root sources run first. Dependent sources run after parent discovery. Independent sources continue when another source fails. A failed required parent blocks its children. An optional Preview failure does not block Core acquisition.

Logical task identity includes source, resource or batch, window, mode, catalog version, profile, and observation time. Attempt identity is separate.

## Shared demonstration and enterprise path

The engine calls `ApiClient.execute_source` and `ApiClient.send`. It does not contain a demonstration-only extractor. Scenario R executed a catalog-driven capacity task through the shared client and local HTTP transport with mocked enterprise authentication. The contacted host was `127.0.0.1`.
