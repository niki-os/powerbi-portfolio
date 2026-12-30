# Fictional tenant state model

The demonstration simulator generates API responses from tenant state. It does not read preconstructed analytical tables.

## Version

DE-03 introduces `kinfield-tenant-state-1` for simulator development. DE-04.1C expands the default simulator state to `kinfield-tenant-state-3` with fictional report definitions. DE-04.1D expands the default simulator state to `kinfield-tenant-state-4` with fictional TMDL and TMSL definitions. DE-04.1E expands the default simulator state to `kinfield-tenant-state-5` with documented TMDL default format selection and corrected active and inactive relationships. Earlier tenant-state versions remain loadable. Expanded tenant state is not the official analytical baseline. `kinfield-evidence-4` remains the reproducible analytical evidence version.

Generation defaults:

- seed `20261229`
- simulation time `2026-12-15T12:00:00Z`
- size `small` or `demo`

Equivalent seed, size, and simulation time reproduce the same identifiers and relationships.

## Entities

The model includes tenant settings, workspaces, capacities, reports, semantic models, dashboards, dataflows, Fabric items, users, groups, memberships, service principals, workspace role assignments, license assignments, subscribed SKUs, refresh history, refreshables, caller-visible gateways, activity events, and unused-artifact enrichment rows.

Historical fields include creation, modification, and event timestamps. Simulation time is configurable.

## Separation

Tenant state is distinct from:

- API response generation
- supplementary evidence
- previously persisted Bronze evidence
- evidence-4 fixture replay

Employment status, commercial expenditure, incidents, and unsupported telemetry are not represented as native Microsoft API attributes.

## Identifiers

Identifiers are deterministic hashes of seed, entity kind, and index. Extraction logic is not hardcoded to Kinfield fixture GUIDs. The small demonstration tenant is sufficient for DE-03 contract tests. Enterprise-scale benchmarking is deferred.
