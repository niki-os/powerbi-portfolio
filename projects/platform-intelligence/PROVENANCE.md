# Provenance

This project was written for a personal portfolio. It uses public Microsoft documentation, original Python, original configuration, and fictional smoke data. Independent development does not establish legal clearance to implement a scoring framework or to copy an employer's system.

No employer system, account, repository, notebook, configuration, or dataset was accessed.

## Public documentation

Pages below were read on 17 December 2026.

| Topic | URL |
| --- | --- |
| Modified workspaces | https://learn.microsoft.com/en-us/rest/api/power-bi/admin/workspace-info-get-modified-workspaces |
| Scan submission | https://learn.microsoft.com/en-us/rest/api/power-bi/admin/workspace-info-post-workspace-info |
| Scan status | https://learn.microsoft.com/en-us/rest/api/power-bi/admin/workspace-info-get-scan-status |
| Scan result | https://learn.microsoft.com/en-us/rest/api/power-bi/admin/workspace-info-get-scan-result |
| Scanner run guide | https://learn.microsoft.com/en-us/fabric/governance/metadata-scanning-run |
| Activity events | https://learn.microsoft.com/en-us/rest/api/power-bi/admin/get-activity-events |
| Refresh history | https://learn.microsoft.com/en-us/rest/api/power-bi/datasets/get-refresh-history-in-group |
| Capacities | https://learn.microsoft.com/en-us/rest/api/power-bi/admin/get-capacities-as-admin |
| Workspace users | https://learn.microsoft.com/en-us/rest/api/power-bi/admin/groups-get-group-users-as-admin |
| Gateways | https://learn.microsoft.com/en-us/rest/api/power-bi/gateways/get-gateways |
| Fabric admin workspaces | https://learn.microsoft.com/en-us/rest/api/fabric/admin/workspaces/list-workspaces |
| Fabric items | https://learn.microsoft.com/en-us/rest/api/fabric/core/items/list-items |
| Graph users | https://learn.microsoft.com/en-us/graph/api/user-list |
| License details | https://learn.microsoft.com/en-us/graph/api/user-list-licensedetails |
| Subscribed SKUs | https://learn.microsoft.com/en-us/graph/api/subscribedsku-list |

Fixture field names follow those pages. Smoke identifiers, names, and activity rows are original. Microsoft sample tenants, sample user names, and sample JSON bodies are not copied.

## Documented contracts and demonstration contracts

API-shaped fixtures imitate published request paths, pagination, and response fields. The simulator returns those fixtures. It is not the Microsoft service.

Supplementary files are original demonstration contracts. Their `contract` field is `original_demonstration`. They are not described as Power BI, Fabric, or Graph responses. Capacity performance, gateway availability intervals, incidents, expenditure, ownership, and governance files are in this group because the reviewed public APIs do not provide those histories.

## Distinctions called out in the fixtures

- Scanner status samples document `NotStarted` and `Succeeded`. The run guide says to wait until the scan succeeds or fails. The simulator also emits `Running` and `Failed` so tests can cover in-progress and failed completion. Those two strings are not claimed as sample enum values.
- The endorsement sample literal used here is `Certified`. `Promoted` is discussed in endorsement overview documentation and is not used as a scan enum in this fixture.
- Power BI admin pages reviewed for this phase describe request limits. Fabric admin workspace responses document HTTP 429 and `Retry-After`. The simulator can emit 429 with `Retry-After` on any route as a fault. Logs label that event as simulated.
- Activity Events in production is limited to a recent window, documented as 28 days, and each request covers one UTC day. The smoke dates are outside a live retention window. The simulator serves them only as fixtures.
- Get Gateways returns the caller's current gateways. `gatewayStatus` is a documented string. The sample response omits it. Historical availability is a supplementary file.
- Get Capacities returns inventory fields such as id, display name, SKU, state, region, and admins. Utilization and rejection counts are supplementary.

## Dependencies

| Package | Role | License |
| --- | --- | --- |
| Python 3.11+ standard library | Ingestion, JSON, hashing, CLI | Python Software Foundation License |
| pytest 8.3 or newer | Automated tests, optional extra | MIT |

There is no runtime dependency beyond the Python standard library. Pytest is installed only for development.

## Original design choices

- JSON configuration instead of YAML, so the project does not add a parser dependency.
- One transport method, `send(request) -> response`. Ingestion does not import fixture internals.
- Local files for Bronze. No database and no lakehouse in this phase.
- A logical checkpoint commit happens only after the manifest file is written and only when the extraction is complete.
- Identical observation window and payload hash is one logical extraction. A different payload for the same window is another historical snapshot.
