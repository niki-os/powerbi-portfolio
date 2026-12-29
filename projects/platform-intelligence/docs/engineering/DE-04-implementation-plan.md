# DE-04 implementation plan

Starting commit: `8c5992c683c0cd398a0dd7923761284948b23340`.

## Findings

- New demonstration extraction still depends on `config/sources.json` for strategies, smoke GUIDs, and groups.
- Catalog-1 already describes dependencies, fan-out, pagination, and checkpoints, but it is not the active registry.
- G052 remains: registry placeholders use `{group_id}` while the catalog uses `{groupId}`.
- Checkpoints are source-scoped and advance only after complete extraction, but they do not isolate resources or pending scanner jobs.
- Replay and evidence-4 still require the historical fixture path and the frozen legacy registry.

## Components retained

- Shared API client, auth providers, HTTP transport, tenant-state simulator
- Existing extractors for historical smoke and evidence-4 replay
- Bronze payload store and supplementary intake
- Evidence-4 generator, replay, Silver, Gold, and scoring

## Components enhanced

- Catalog validation and runtime eligibility
- Retry classification, including jitter and elapsed-time bounds
- Checkpoint isolation and recovery
- CLI composition
- Tenant-state generation only where ingestion scenarios require it

## Components replaced for new runs

- `sources.json` is no longer the active registry for new catalog-driven ingestion
- Hardcoded smoke resource identifiers are not used by the new engine

## New components

- `source-catalog-2` executable catalog
- Ingestion planner, discovery, fan-out, and execution engine
- Catalog-driven extraction strategies
- Rate limiter and bounded concurrency
- Execution state, completeness model, Core and Extended profiles

## Compatibility adapters

- Frozen `sources.json` and catalog-1 remain for historical replay and DE-02 validation
- Legacy `run` and `replay` commands remain available

## Migration sequence

1. Emit and validate catalog-2 with consistent placeholders.
2. Implement catalog-driven planning and execution.
3. Validate Core tenant-state ingestion without resource identifier lists.
4. Confirm historical replay still works.
5. Cut new runs over only after that gate passes.

## Validation strategy

Focused unit tests, scenarios A-S with independent tenant-state expectations, and isolated evidence-4 regression.

## Deferred

DE-05 Bronze redesign, Silver/Gold/KPI changes, live tenant validation, operational scheduler, and DE-10 benchmarking.
