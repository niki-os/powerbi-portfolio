# Enterprise transferability assessment

Audit date: 29 December 2026. HEAD at DE-01: `438e578b502a259618787f12241e5b65162293dd`.  
DE-02 update: 29 December 2026.  
DE-04 update: 29 December 2026.

This assessment describes what would have to change to run the framework in an authorized enterprise tenant. It does not claim that the current implementation is configuration-only transferable. Live tenant integration testing is outside the current project scope.

Related documents: [API source contract register](api-source-contract-register.md), [gap register](engineering-gap-register.md), [target architecture](target-architecture.md).

## Current transferability conclusion

The current framework can run locally against Kinfield fixtures without a service principal, Azure application registration, live tenant, extra licenses, or paid cloud infrastructure. That demonstration independence is a strength.

DE-03 added an HTTP transport, authentication providers, token-audience handling, and placeholder enterprise configuration. DE-04 added catalog-driven discovery, fan-out, incremental ingestion, recovery, rate limiting, and bounded concurrency on the shared client. The framework still cannot be described as live-transferable. Enterprise authentication and HTTP were mock-tested only. Several sources still have documented service principal limitations. Live Microsoft execution remains outside the current project scope.

## What must change for an enterprise tenant

| Change | Classification | Current evidence |
| --- | --- | --- |
| Tenant id, workspace scope, and source enablement | Configuration | `config/sources.json` currently hardcodes demonstration GUIDs in smoke sources |
| Endpoint base URLs and API versions | Configuration | URLs are currently simulator origins or fixture paths |
| Environment overlay for demonstration versus enterprise | Configuration | Only Kinfield demonstration configs exist |
| Storage root and later storage provider | Configuration, then infrastructure | Local `runtime/` paths |
| Source schedules and refresh frequencies | Configuration | No independent schedules |
| Organization policy such as unused thresholds and approved groups | Organization-specific policy | `config/analytics.json` and scoring configs |
| Service principal application registration | Credential provisioning | Not implemented |
| Client secret or certificate | Credential provisioning | Not implemented |
| Token audience per API family | Code modification | `ApiRequest` has no headers or audience |
| HTTP transport | Code modification | Implemented and locally tested. Live Microsoft calls were not made |
| Authentication provider | Code modification | Simulated and Azure Identity providers implemented. Live tokens were not acquired |
| Secret redaction in logs and Bronze | Code modification | Request URLs are recovered from logs; headers are not modeled |
| Admin API tenant setting for service principals | Tenant administration | Documented requirement; not exercised |
| Power BI admin API permissions without admin-consent-required Power BI permissions | Permission assignment | Documented requirement |
| Graph application permissions for users, groups, and subscribed SKUs | Permission assignment | Documented for those APIs |
| Fabric admin or workspace permissions | Permission assignment | Fabric pages document role or admin requirements |
| License details acquisition | Permission assignment, tenant administration, or code modification | Application permissions are not supported |
| Get Gateways caller scope | Permission assignment or source limitation | Documented as returning gateways for which the caller is an admin |
| Refresh history dataset Write | Permission assignment | Documented dataset permission |
| Scanner and admin API enablement | Tenant administration | Documented tenant settings |
| Capacity and licensing prerequisites | Tenant administration | Documented on several admin APIs |
| Integration validation against the real tenant | Integration validation | Out of current scope |
| Supplementary ownership, incident, cost, and policy files | Organization-specific policy | Currently fictional demonstration contracts |
| Packaging and install procedure | Infrastructure provisioning | Project virtual environment only |
| Data migration from demonstration Bronze | Data migration | Demonstration evidence must not be mixed with tenant evidence |

## Authentication and permissions

Power BI REST, Microsoft Graph, and Fabric REST use different token audiences. A single token must not be assumed valid across families.

Power BI admin APIs that support service principal authentication document that the Microsoft Entra app must not have admin-consent-required Power BI permissions, and that **Service principals can access read-only admin APIs** must be enabled.

Not every configured source is equally transferable:

| Source | Transferability note |
| --- | --- |
| Power BI activity events, scanner, capacities, groups, group users | Documented admin APIs with service principal guidance, subject to tenant settings |
| Dataset refresh history | Documented, but requires dataset Write |
| Admin Get Refreshables | Documented admin API; not currently configured |
| Fabric admin workspaces | Documented admin API |
| Fabric Core items | Documented, but requires workspace viewer role |
| Fabric Admin items | Preview; approval required |
| Graph users, groups, members, subscribedSkus | Application permissions are documented |
| Graph licenseDetails | Application permissions are not supported. Decision 1 prohibits delegated acquisition. Use `assignedLicenses` later |
| Graph user license assignments | Documented application-compatible alternative. Not yet executable |
| Graph groups and memberships | Application permissions documented. v1.0 members omit service principals |
| Admin Get Refreshables | Documented admin API; specified in DE-02; not currently executable |
| Get Gateways | Caller-scoped; service principal support is not clearly documented on the reviewed page. Decision 6 retains the limitation |
| Fabric Admin items | Preview; optional under Decision 2 |
| Supplementary files | Not API output |

See the contract register for URLs and access dates.

## Security considerations

- Demonstration mode must continue to require no secrets.
- Enterprise mode must keep secrets out of source control, logs, Bronze payloads where possible, and generated showcase artifacts.
- Activity events, access lists, and identity extracts contain personally identifiable information and operational evidence. Retention and access controls are organization-specific.
- Public repository artifacts must remain fictional.
- Logging should record request identity and status without recording tokens or secrets.
- Bronze should preserve original response bodies for replay, with a documented handling rule for sensitive attributes.

## Configuration-only claim

A configuration-only transfer is the target, not the current state. After HTTP transport, authentication, source-contract corrections, and configuration overlays exist, a later assessment can re-evaluate that claim. Remaining organization-specific policy and tenant administration will still be required.

## Live integration validation still required later

These items cannot be closed by simulation alone:

- Real token acquisition and audience correctness
- Tenant setting and permission enforcement
- Actual throttling and `Retry-After` behavior
- Scanner job timing and result retention
- Activity event retention and late arrival
- Graph pagination and directory consistency
- Fabric continuation tokens and preview API behavior
- Refresh history permission failures
- Gateway listing scope
- License details delegated or alternative acquisition
- End-to-end freshness against a live tenant

Until those tests exist, the framework must not be described as production-validated or live-connected.

DE-02 added [enterprise-api-prerequisites.md](enterprise-api-prerequisites.md). That matrix is a configuration checklist, not evidence of a live connection. The demonstration remains credential-free.

## DE-05 Bronze transferability

Implemented and validated locally: content-addressable payload storage, independent observations, integrity verification, point-in-time selection, sanitized inspection, and controlled fictional publication.

Architecturally supported but not implemented: Azure Data Lake, Blob Storage, and OneLake adapters.

Requires an enterprise storage adapter: conditional object creation, listing consistency, and object versioning.

Requires enterprise security configuration: encryption, managed identity, RBAC, retention, legal hold, and audit logs.

Requires additional engineering: distributed execution, garbage collection, and production Silver parsers.

Requires live validation: enterprise HTTP acquisition and tenant permission enforcement.

The local Bronze store is transferable as an architecture. It is not a production deployment.

## Demonstration independence

The demonstration environment must remain usable with:

- No service principal
- No Azure application registration
- No live Power BI or Fabric tenant
- No additional Microsoft licenses
- No paid cloud infrastructure
- No employer system access

The target architecture preserves that constraint by using a simulated authentication provider and simulated transport in demonstration mode.
