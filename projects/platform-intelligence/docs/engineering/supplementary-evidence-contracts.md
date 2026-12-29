# Supplementary evidence contracts

Documentation access date: 29 December 2026.

Supplementary sources are not Microsoft API responses. Demonstration files may implement these contracts with fictional evidence. Enterprise acquisition must be portable and must not depend on Kinfield file names.

Current executable supplementary sources remain in `config/sources.json`. The catalog adds `supplementary.employment_status` and `supplementary.gateway_inventory`.

## Review of the 15 current sources

| Source | Still necessary? | Class | Disposition |
| --- | --- | --- | --- |
| `supplementary.ownership_registry` | Yes, until API owner fields are mapped and approved | Organization-specific / residual | Retain. Prefer scanner `configuredBy` and item users later |
| `supplementary.item_permissions` | Residual only | Residual grants | Retain until scanner and admin item-user APIs are implemented |
| `supplementary.freshness_requirements` | Yes | Organization-specific configuration | Retain |
| `supplementary.gateway_architecture` | Policy remainder only | Derived plus policy | Prefer derivation from datasource evidence |
| `supplementary.gateway_availability` | Yes | Operational telemetry | Retain. Get Gateways has no history |
| `supplementary.incidents` | Yes | External system | Retain |
| `supplementary.capacity_performance` | Yes, until a telemetry adapter exists | Supported export / telemetry | Retain. Not Get Capacities output |
| `supplementary.license_expenditure` | Yes | Commercial | Retain |
| `supplementary.capacity_expenditure` | Yes | Commercial | Retain |
| `supplementary.workload_requirements` | Yes | Organization-specific configuration | Retain |
| `supplementary.governance_policy` | Yes | Organization-specific policy | Retain |
| `supplementary.governance_exceptions` | Yes | Manually maintained reference | Retain |
| `supplementary.approved_external_admins` | Yes | Organization-specific policy | Retain |
| `supplementary.adoption_targets` | Optional for inventory; required by current adoption scoring | Organization-specific policy | Retain for current KPIs |
| `supplementary.content_lifecycle` | Yes for dates APIs do not provide | Derived plus residual | Prefer API created dates and snapshot deletion later |

No current supplementary source is removed in DE-02. Scoring still expects several of them. Removal would be an analytical change requiring approval.

## Common contract fields

Every supplementary source must declare:

- Stable source identifier
- Business purpose
- Evidence owner or responsible system
- Acquisition method
- Expected schema
- Entity identifiers
- Effective dates
- Observation timestamps
- Evidence availability timestamps
- Update frequency
- Completeness requirements
- Validation requirements
- Historical retention
- Missing evidence behavior
- Security and privacy considerations

Missing files are unavailable. An empty file is complete empty only when the contract says so.

## Portable schemas

The current demonstration field lists in `config/sources.json` remain the executable schemas. Enterprise files must use the same logical fields without Kinfield identifiers.

### Operational and external

| Source | Owner | Method | Identity | Missing behavior |
| --- | --- | --- | --- | --- |
| ownership registry | Data owner / governance office | Export or maintained register | item id + type | KPI unavailable if ownership rows are missing |
| item permissions | Access administration | Export of residual grants | workspace + item + principal | Missing is not "no sharing" |
| gateway availability | Platform operations | Monitoring export | gateway id + interval | Unknown minutes cannot be treated as available |
| incidents | Incident system | Export | incident id | Missing file makes incident KPIs unavailable |
| capacity performance | Capacity operations | Metrics export or event aggregation | capacity id + hour | Unobserved hours are not healthy minutes |
| gateway inventory | Platform operations | Admin export or maintained register | gateway id | Required while Get Gateways remains caller-scoped |
| employment status | HR or identity governance | Export | principal id | Enabled account is not employed |

### Configuration and policy

Freshness requirements, workload requirements, governance policy, exceptions, approved external admins, and adoption targets are organization configuration. They are versioned, effective-dated where applicable, and never labeled as API output.

### Commercial

License and capacity expenditure are finance evidence. Graph SKU inventory and capacity SKU are not substitutes.

## Derived rather than supplementary

- Gateway architecture class can be derived from datasource and gateway evidence, with a residual policy override.
- Content created/deleted timestamps should be derived from APIs and snapshots where those timestamps exist.
- Activity classification is derived in Silver after the approved move. It is not a supplementary source.

## Security and privacy

Access, identity, activity, and ownership evidence can contain personal data. Demonstration artifacts remain fictional. Enterprise retention and access control are organization-specific. Secrets do not belong in supplementary files.
