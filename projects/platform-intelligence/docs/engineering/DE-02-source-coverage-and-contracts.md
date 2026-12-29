# DE-02 source coverage and extraction contracts

Phase date: 29 December 2026.  
Branch: `feature/platform-intelligence`.  
Starting commit: `d7b73ef13177adc2af6bf177d39ccb9f7f1b652c`.

This phase establishes the acquisition architecture for platform intelligence. It does not implement HTTP transport, authentication, simulator redesign, fan-out, Bronze/Silver/Gold changes, KPI changes, scoring changes, report work, or a new Kinfield evidence version.

Authoritative machine-readable contracts: `config/contracts/source-catalog-1.json`.  
Executable demonstration registry, unchanged: `config/sources.json`.

Related documents are listed in section 8.

## 1. Executive summary

The current pipeline collects 12 API-shaped sources and 15 supplementary sources. That set is enough for the Kinfield demonstration scorecard. It is not a complete unattended enterprise foundation.

DE-02 independently re-verified public Microsoft documentation on 29 December 2026 and produced a versioned catalog of 49 sources:

| Class | Count |
| --- | --- |
| API | 30 |
| Telemetry or export | 2 |
| Supplementary | 17 |
| Current executable, matching `sources.json` | 27 |
| Proposed | 19 |
| Optional | 3 |

The catalog keeps `config/sources.json` executable so the current pipeline does not break. Proposed sources are specified, not extracted.

The six owner-approved decisions are recorded in the architecture decision register. Delegated authentication is out of scope. Preview APIs are optional. Gateway limitations are explicit. Activity classification and scoring separation remain later-phase work. A new Kinfield evidence version is permitted later and was not generated here.

## 2. Major findings

1. Graph `licenseDetails` documents Application permissions as not supported. Unattended licensing must use user `assignedLicenses` and `licenseAssignmentStates`. The current KPI wording still refers to license details and needs later analytical approval before the executable source changes.
2. Admin Get Refreshables is the documented tenant refresh inventory. Per-dataset refresh history requires dataset Write and remains a detail source.
3. Get Gateways is caller-scoped. Service principal support is not documented on the reviewed page. No admin tenant gateway list was found.
4. Fabric Core List Items is generally available and requires a viewer workspace role. Fabric Admin List Items is Preview and optional.
5. Graph groups and memberships are absent from the executable registry and are essential for group-based access. Graph v1.0 list members has a documented known issue omitting service principals.
6. Activity Events pagination uses `continuationUri` and `continuationToken`. `lastResultSet` is undocumented and remains in the current simulator.
7. Capacity utilization is not returned by Get Capacities As Admin. Real-Time hub events and the Capacity Metrics app are supported monitoring paths, not native admin inventory.
8. Power BI admin service principal guidance conflicts with a troubleshooting page that mentions application permissions. Live testing is required.
9. Get Refreshables documents `$top` as required, while the sample request omits it. The URI parameter table is treated as authoritative until live validation.
10. Graph List groups currently lists `Group-NestingSupport.ReadWrite.All` as least privileged. Live permission confirmation is required.

## 3. Source acquisition strategy

Collect information that supports operational, analytical, governance, discovery, or optimization use. Do not add endpoints merely to increase count.

Contracts are tenant-independent. Authentication support, permission, scope, and tenant settings decide whether a documented endpoint is a viable unattended source.

Evidence classes remain distinct: successful, empty complete, partial, unavailable, unsupported, and not applicable. Missing evidence is never treated as a successful empty result.

The minimum viable unattended foundation is listed in [source-coverage-matrix.md](source-coverage-matrix.md). Essential sources that cannot be acquired unattended have an alternative or an explicit limitation:

| Essential need | Alternative or limitation |
| --- | --- |
| License assignment | `graph.user_license_assignments` |
| Tenant refresh inventory | `powerbi.refreshables` |
| Gateway inventory | Datasource `gatewayId` plus supplementary gateway inventory |
| Group expansion | Graph groups and members, with the v1.0 service principal limitation |
| Fabric items | GA per-workspace list with viewer role; optional Preview admin items |
| Employment | Supplementary employment evidence |
| Incidents, gateway history, cost, utilization | Supplementary or supported export |

## 4. Approved decisions

| Decision | Record |
| --- | --- |
| No delegated authentication | ADR-15 |
| Preview APIs permitted with restrictions | ADR-16 |
| Activity classification belongs in Silver | ADR-17 |
| Scoring is a downstream consumer of Gold | ADR-18 |
| New fictional evidence versions are permitted | ADR-19 |
| Gateway endpoint limitations must be explicit | ADR-20 |

## 5. Catalog and examples

| Artifact | Location |
| --- | --- |
| Catalog | `config/contracts/source-catalog-1.json` |
| Schema | `config/contracts/source-catalog.schema.json` |
| Validator | `src/platform_intelligence/source_contracts.py` |
| Tests | `tests/unit/test_source_contracts.py` |
| Examples | `fixtures/contracts/` |
| Emitters | `tools/emit_source_catalog.py`, `tools/emit_contract_examples.py` |

The catalog will become the authoritative registry only after a later phase can execute the proposed sources. Until then, `current_executable` identifiers must match `sources.json`.

## 6. Recommendations

1. Implement DE-03 against these contracts: simulated auth, contract simulator, and HTTP abstraction. Do not generate a new Kinfield evidence version until that simulator exists and is approved.
2. Keep Preview admin items disabled by default.
3. Keep Get Gateways configured with the documented limitation.
4. Do not change KPI definitions when license or refresh sources are later replaced. Approve any evidence-contract mapping first.
5. Resolve the Power BI admin 401 documentation conflict with live testing, not by assumption.

## 7. Unresolved items

- Get Gateways service principal behavior
- Power BI admin 401 troubleshooting conflict
- Graph List groups least-privileged permission
- Deleted-user retention window
- Refreshables `$top` sample inconsistency
- Preview admin items production suitability
- Whether assignedLicenses is sufficient for the approved licensing KPI without a wording change

## 8. Document map

| Document | Role |
| --- | --- |
| [api-source-contract-register.md](api-source-contract-register.md) | Endpoint contracts |
| [source-coverage-matrix.md](source-coverage-matrix.md) | Domain coverage |
| [source-authority-and-reconciliation.md](source-authority-and-reconciliation.md) | Overlapping evidence |
| [source-dependency-and-extraction-plan.md](source-dependency-and-extraction-plan.md) | Discovery and scheduling |
| [supplementary-evidence-contracts.md](supplementary-evidence-contracts.md) | Non-API evidence |
| [api-simulator-requirements.md](api-simulator-requirements.md) | DE-03 simulator requirements |
| [enterprise-api-prerequisites.md](enterprise-api-prerequisites.md) | Deployment prerequisites |
| [analytical-source-coverage.md](analytical-source-coverage.md) | KPI and domain mapping |
| [DE-02-regression-baseline.md](DE-02-regression-baseline.md) | Isolated baseline |
