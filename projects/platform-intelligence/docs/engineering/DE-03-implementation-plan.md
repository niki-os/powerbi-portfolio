# DE-03 implementation plan

Starting commit: `a28af00c2b58c22d1c5a2263103128b9de331ca1`.

This plan is the DE-03 starting design. It does not authorize DE-04 fan-out, Bronze redesign, Silver/Gold changes, or report work.

## Coupling found

- Extractors call `transport.send(ApiRequest)` and parse JSON. `ApiRequest` has no headers, family, or correlation id.
- `SimulatedTransport` and `KinfieldTransport` return fixture files. Scanner submit ignores the workspace batch.
- Activity extraction still accepts undocumented `lastResultSet`, while also stopping when `continuationUri` is absent.
- Persistence and logs hardcode `origin: simulator`.
- `config/sources.json` remains the executable registry. The DE-02 catalog is validation-only.

## Components retained

- Extraction strategies in `extract.py`
- Bounded retry policy
- Bronze store, checkpoints, supplementary intake
- Smoke fixture transport for existing unit tests
- Kinfield fixture replay for `kinfield-evidence-4`
- Legacy `config/sources.json` until DE-04 compatibility validation

## Components enhanced

- Request and response abstractions
- Retry integration for transport errors and one bounded token renewal
- Persistence and logging origin metadata
- CLI composition
- Continuation URL host checks

## Components replaced as the primary demonstration path

- Fixture-file replay is no longer the primary new demonstration transport
- Fixture files remain for unit tests, historical replay, and contract examples

## New components

- Shared API client
- Simulated and enterprise authentication providers
- HTTP transport
- Execution-mode composition
- Fictional tenant state
- Stateful endpoint simulator
- Failure injection
- Catalog runtime resolution

## Compatibility adapters

- `ApiClient.send` preserves the existing transport boundary
- Legacy smoke and Kinfield transports keep `origin: simulator` so current tests remain valid
- New paths record a more specific `evidence_origin`

## Deferred

- Full discovery, fan-out, scheduling, and registry retirement: DE-04
- Bronze storage redesign: DE-05
- Activity classification move: later Silver phase
- Scoring publication split: later Gold phase
- Live Microsoft tenant validation
