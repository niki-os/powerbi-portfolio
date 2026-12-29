# Target architecture

Audit date: 29 December 2026. HEAD: `438e578b502a259618787f12241e5b65162293dd`.

This document describes the recommended target architecture. It is not implemented. Current-state findings are in [DE-01-architecture-audit.md](DE-01-architecture-audit.md). Decisions are in [architecture-decision-register.md](architecture-decision-register.md).

## Current-state architecture

The current demonstration path is:

```text
Kinfield generator
  -> API-shaped fixture files
  -> SimulatedTransport or KinfieldTransport
  -> extractor
  -> local Bronze
  -> Silver
  -> Gold KPI actuals
  -> scoring application
  -> Power BI export
```

`docs/architecture.md` already records that authenticated HTTP is not implemented. Fan-out for workspaces, models, and users exists in `replay.py`, not in the shared runner. Scoring writes assessment facts into the Gold directory.

## Target logical architecture

Shared components are used by both demonstration and enterprise execution. Path-specific components are marked.

```mermaid
flowchart TB
    subgraph demo [Demonstration only]
        tenantState[Fictional tenant state]
        simulator[Contract-faithful API simulator]
        simAuth[Simulated authentication provider]
    end

    subgraph enterprise [Enterprise only]
        liveApis[Documented Microsoft APIs]
        httpTransport[Enterprise HTTP transport]
        spAuth[Service principal authentication provider]
    end

    subgraph shared [Shared]
        sourceConfig[Source configuration]
        strategies[Endpoint extraction strategies]
        engine[Shared ingestion engine]
        checkpoints[Checkpoints and watermarks]
        bronze[Bronze evidence storage]
        silver[Silver operational intelligence]
        gold[Gold analytical intelligence]
        scoring[Assessment and scoring application]
        orch[Pipeline orchestration]
        obs[Pipeline observability]
        dq[Data quality and validation]
        consumers[Downstream consumers]
    end

    tenantState --> simulator
    simAuth --> simulator
    simulator --> engine
    liveApis --> httpTransport
    spAuth --> httpTransport
    httpTransport --> engine
    sourceConfig --> strategies
    strategies --> engine
    engine --> bronze
    engine --> checkpoints
    bronze --> silver
    silver --> gold
    gold --> scoring
    gold --> consumers
    scoring --> consumers
    engine --> obs
    silver --> dq
    gold --> dq
    orch --> engine
    orch --> silver
    orch --> gold
    orch --> scoring
```

## Component architecture

```mermaid
flowchart LR
    subgraph configLayer [Configuration]
        sources[sources.json]
        ingestion[ingestion and environment overlays]
        policy[policy and scoring configs]
        classification[activity-operations.json]
    end

    subgraph transportLayer [Transport boundary]
        send["send(request) -> response"]
        simT[Simulated transport]
        httpT[HTTP transport]
        auth[Authentication providers]
    end

    subgraph extractLayer [Extraction]
        snapshot[snapshot_paginated]
        daily[incremental_daily]
        scan[async_scan]
        fanout[discovery and fan-out]
        supp[supplementary intake]
    end

    subgraph persistLayer [Persistence]
        bronzeStore[Bronze store contract]
        localFs[Local filesystem]
        futureStore[Object storage or OneLake later]
        checkpointStore[Checkpoint store]
    end

    sources --> fanout
    ingestion --> send
    simT --> send
    httpT --> send
    auth --> simT
    auth --> httpT
    send --> snapshot
    send --> daily
    send --> scan
    fanout --> snapshot
    fanout --> daily
    fanout --> scan
    snapshot --> bronzeStore
    daily --> bronzeStore
    scan --> bronzeStore
    supp --> bronzeStore
    bronzeStore --> localFs
    bronzeStore -.-> futureStore
    bronzeStore --> checkpointStore
```

## Data flow

```mermaid
flowchart TD
    stateOrTenant[Tenant state or live APIs]
    responses[Contract responses]
    raw[Bronze payloads, request metadata, manifests]
    ops[Silver entities, events, relationships, coverage]
    domains[Gold analytical domains]
    actuals[KPI actuals]
    assessment[Assessment and scoring outputs]
    export[Semantic model and report exports]
    health[Pipeline observability dataset]

    stateOrTenant --> responses
    responses --> raw
    raw --> ops
    ops --> domains
    domains --> actuals
    actuals --> assessment
    domains --> export
    assessment --> export
    raw --> health
```

Gold domains:

| Domain | Typical outputs |
| --- | --- |
| Inventory Intelligence | Item inventory, lifecycle, inactivity, ownership |
| Governance Intelligence | Access, sharing, exceptions, policy compliance |
| Semantic Model Intelligence | Bindings, refresh, freshness, reuse, gateway dependency |
| Operational Intelligence | Incidents, gateway availability, refresh reliability |
| Adoption Intelligence | Consumption, active users, endorsement use |
| Capacity and FinOps Intelligence | Capacity assignment, utilization evidence, demonstration or enterprise cost |

KPI actuals remain approved business calculations over those domains. Scoring remains a downstream application.

## Demonstration execution sequence

```mermaid
sequenceDiagram
    participant Runner as Local runner
    participant Auth as Simulated auth
    participant Sim as API simulator
    participant State as Fictional tenant state
    participant Engine as Ingestion engine
    participant Bronze as Bronze store

    Runner->>Engine: Run source or pipeline
    Engine->>Auth: Request audience token
    Auth-->>Engine: Simulated token or 401/403
    Engine->>Sim: Documented request
    Sim->>State: Read state at observation time
    State-->>Sim: Entities and events
    Sim-->>Engine: Contract response
    Engine->>Bronze: Persist bytes, request metadata, manifest
    Engine->>Engine: Advance checkpoint only if complete
```

The scanner sequence remains: discover workspaces, construct the scan body, submit, receive a scan id, poll, retrieve the result, persist, then commit.

## Enterprise execution sequence

```mermaid
sequenceDiagram
    participant Runner as Local or enterprise runner
    participant Auth as Service principal provider
    participant Http as HTTP transport
    participant Api as Microsoft API
    participant Engine as Ingestion engine
    participant Bronze as Bronze store

    Runner->>Engine: Run configured sources
    Engine->>Auth: Request family-specific token
    Auth-->>Engine: Access token
    Engine->>Http: Documented request plus Authorization
    Http->>Api: HTTPS call
    Api-->>Http: Status, headers, body
    Http-->>Engine: ApiResponse
    Engine->>Bronze: Persist original bytes and metadata
    Engine->>Engine: Retry, pace, checkpoint
```

Live tenant execution is outside the current project scope. The enterprise path can be implemented and tested against mocks first.

## Historical replay and recovery

```mermaid
flowchart TD
    versionedState[Versioned tenant state or retained Bronze]
    replay[Replay driver]
    extract[Shared extraction]
    bronzeHist[Historical Bronze]
    recover[Late evidence recovery]
    silverHist[Silver with availability timestamps]
    original[Original assessment cutoff]
    restated[Restated assessment cutoff]

    versionedState --> replay
    replay --> extract
    extract --> bronzeHist
    recover --> bronzeHist
    bronzeHist --> silverHist
    silverHist --> original
    silverHist --> restated
```

Historical assessments must continue to use evidence available by the assessment cutoff. Recovered evidence creates a restatement. It does not rewrite the original assessment.

## Shared versus path-specific components

| Component | Demonstration | Enterprise |
| --- | --- | --- |
| Fictional tenant state | Required | Not used |
| Contract simulator | Required | Not used |
| Simulated auth provider | Required | Not used |
| HTTP transport | Optional loopback adapter | Required |
| Service principal provider | Not required | Required |
| Source configuration | Shared, with demonstration overlays | Shared, with tenant overlays |
| Extraction strategies | Shared | Shared |
| Ingestion engine | Shared | Shared |
| Checkpoints | Shared | Shared |
| Bronze, Silver, Gold | Shared contracts | Shared contracts, different storage later |
| Scoring application | Shared | Shared |
| Orchestration | Local runner | Local runner plus later scheduler adapter |
| Validation | Shared, plus simulator contract tests | Shared, plus live integration tests later |

## Component boundaries

| Boundary | Responsibility |
| --- | --- |
| Tenant state | Underlying fictional inventory, identity, activity, and operations |
| Simulator | Documented request validation and response emission |
| Auth provider | Token acquisition, cache, renewal, redaction |
| Transport | `send` implementation |
| Strategy | Endpoint-specific pagination, windows, async jobs, fan-out |
| Engine | Run identity, retry, isolation, manifests, checkpoints |
| Bronze | Immutable raw evidence |
| Silver | Reusable operational model |
| Gold | Reusable analytical domains and KPI actuals |
| Scoring | Policy application over actuals |
| Observability | Pipeline health independent of the scorecard |

## Deployment model

Demonstration deployment remains local Python, local files, and no credentials.

Enterprise deployment should change configuration, credentials, tenant settings, permissions, storage location, schedules, and organization policy. Code changes should be limited to unimplemented providers and adapters identified in the gap register. Current code does not support a configuration-only transfer.

## What is retained from the current design

- Source registry and strategy names
- `send` transport boundary
- Scanner, daily activity, and pagination extractors
- Retry and `Retry-After` handling
- Atomic Bronze writes, checksums, manifests, and logical commits
- Independent validators
- Versioned Kinfield evidence and assessment restatement
- Approved KPI and scoring definitions

## What is replaced or substantially refactored

- Fixture-file simulator, replaced by tenant-state projection
- Kinfield-only fan-out in `replay.py`
- Hardcoded simulator origin
- Service-principal-incompatible sources, after approval
- Gold-only activity classification, after approval
- Scoring publication mixed into Gold, after approval
