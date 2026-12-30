# Metadata authentication and access

Research date: 29 December 2026.

The framework continues to require unattended application or workload identity. Delegated user authentication is not a framework requirement. Optional enrichment must not prevent core ingestion. No live authentication was attempted.

Related documents: [interface assessment](metadata-interface-assessment.md), [implementation plan](DE-04.1-implementation-plan.md).

## Classification rules

| Classification | Meaning |
| --- | --- |
| Supported | Official documentation states service principal or managed identity support |
| Supported with tenant settings | Additional tenant settings are required |
| Supported with resource permissions | Workspace or item access is required |
| Supported with capacity or licensing | Premium, PPU, Embedded, or equivalent is required |
| Delegated only | Unattended use is not documented |
| Unresolved | Official documentation is incomplete or conflicting |
| Unsupported | Official documentation or existing approved decisions exclude unattended use |

## Interface assessment

| Interface | Classification | Documented requirements | Notes |
| --- | --- | --- | --- |
| Scanner APIs | Supported with tenant settings | Fabric admin or service principal; read-only admin API tenant setting; no admin-consent-required Power BI permissions on the app | Schema and expressions need additional metadata-scanning tenant settings |
| Power BI admin reports and datasets | Supported with tenant settings | Same admin API service principal rules | Cataloged, not currently extracted |
| Get Pages In Group | Unresolved | Page documents service principal profiles and delegated report scopes | Regular service principal support requires live validation |
| Fabric admin workspaces and domains | Supported | Service principal and managed identity documented | Tenant admin scope |
| Fabric Get Report Definition | Supported with resource permissions | Service principal supported; read and write permission required | Least privilege cannot stop at Read |
| Fabric Get Semantic Model Definition | Supported with resource permissions | Service principal supported; read and write permission required | Same write-permission constraint |
| Fabric Get Item Definition | Unresolved by type | Support depends on item type | Check the item-type API; do not assume family-wide support |
| XMLA | Supported with capacity or licensing | Service principal documented; workspace Member or Admin; XMLA endpoint enabled | Premium, PPU, or Embedded. Service principals do not work with RLS or OLS |
| Graph users, groups, service principals | Supported | Application permissions as already cataloged | Directory state is not employment status |
| Get Pipelines | Unresolved | Caller access; delegated pipeline scopes documented | Not tenant-wide |
| Get Gateways | Unsupported or unresolved | Existing ADR-20 | Remains restricted |
| Graph licenseDetails | Delegated only | Existing ADR-15 and ADR-21 | Not an unattended source |

## Least privilege

Do not grant tenant-wide or workspace-wide elevated permissions merely to maximize coverage. Definition APIs that require write permission should remain optional. Unauthorized or inaccessible resources must be recorded as restricted, not empty.

Admin scanner access can retrieve tenant metadata without workspace membership. That is already an approved admin-API pattern and should remain tightly controlled.

## Conflicts and validation needs

- Power BI admin 401 documentation conflict from DE-02 remains unresolved.
- Get Pages In Group service principal profile wording is not treated as proof of regular service principal support.
- Scanner default behavior when query flags are omitted is not documented on the PostWorkspaceInfo page and requires live validation.
- Paginated report definition service principal behavior needs a successful documentation fetch and later live validation.

## Core versus optional access

Core acquisition should continue to operate with admin scanner, inventory, activity, Graph, and Fabric workspace listing. Report definitions, model definitions, XMLA, and pipelines are optional and may be unavailable without blocking core ingestion.
