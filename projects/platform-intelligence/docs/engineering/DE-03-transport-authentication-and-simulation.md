# DE-03 — Transport, authentication, and contract-faithful API simulation

Starting commit: `a28af00c2b58c22d1c5a2263103128b9de331ca1`.  
Branch: `feature/platform-intelligence`.

## Objective

DE-03 implements the shared API communication architecture for credential-free demonstration, contract-faithful Microsoft API simulation, and future service-principal enterprise execution. Live Microsoft tenant connectivity was not required and was not used.

## Approved decisions recorded

- ADR-21 Application-compatible license acquisition
- ADR-22 Optional Preview Fabric Admin Items
- ADR-23 Transition to an executable source catalog
- ADR-24 Optional Preview Unused Artifacts enrichment
- ADR-25 In-process demonstration simulator with local HTTP only for enterprise transport tests

## Architecture

```text
Source Contract Catalog
    -> Shared API Client
        -> Authentication Provider
        -> Transport Provider
```

Demonstration mode uses simulated authentication, simulated transport, and fictional tenant state. Enterprise mode uses Azure Identity client credentials and HTTP transport. Both modes use the same client and applicable extractors.

## Scope completed

- Shared request and response abstractions
- Shared API client
- Simulated and enterprise authentication providers
- HTTP transport tested against local endpoints
- Execution-mode composition
- Catalog-driven eligibility and routing
- Deterministic fictional tenant state
- Stateful endpoint simulator
- Failure injection
- Retry and token-renewal integration
- Origin metadata and secret redaction
- Demonstration scenarios A-K

## Out of scope

DE-04 fan-out and registry retirement, Bronze redesign, Silver/Gold changes, KPI changes, report work, live tenant validation, and Prompt 28H remain deferred.

## Results

Focused communication tests passed. Demonstration scenarios A-K passed. Isolated evidence-4 reproduction preserved December official platform score `71.64272297979521`. No Microsoft endpoint was contacted. Evidence-4 remains the official analytical baseline.

See [DE-03-validation-results.md](DE-03-validation-results.md) and [DE-03-demonstration-guide.md](DE-03-demonstration-guide.md).
