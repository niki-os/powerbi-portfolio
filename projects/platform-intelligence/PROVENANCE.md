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

API-shaped fixtures imitate published request paths, pagination, and response fields. Legacy replay still returns those fixtures. The DE-03 demonstration simulator generates responses from fictional tenant state. Neither path is the Microsoft service.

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

Demonstration ingestion still runs from the Python standard library. Pytest is installed for development. Enterprise HTTP and authentication extras are `httpx` and `azure-identity`. DE-03 tests those extras with local endpoints and mocked credentials. DE-04 reuses those extras for catalog-driven loopback HTTP execution. No live Microsoft endpoint was contacted.

Documented request limits used by the DE-04 rate limiter were reviewed on 29 December 2026 from the public Power BI and Fabric REST pages listed above and in `config/rate-limits.json`. Graph throttling uses a framework safety default because a single universal Graph limit is not published.

## Kinfield evidence

The Kinfield population, activity, refreshes, and supplementary files are original fiction generated by `generation/`. Seeds and the date range live in `config/demonstration.json`. Generation does not read the system clock. Evidence runs from 1 Apr 2026 through 15 Dec 2026.

Activity events use documented fields `Id`, `CreationTime`, `Operation`, `Activity`, `UserId`, `Workload`, `WorkspaceId`, `ReportId`, and `DatasetId`. Scanner results use documented workspace, report, and dataset fields. `endorsement` value `Promoted` is included because the endorsement overview documents that badge. The scanner samples reviewed for Prompt 24 show `Certified`. `Promoted` is not claimed to be a sample enum value. `MysteryBadge` is only in a validation fixture.

Capacity hours, gateway intervals, incidents, ownership, item permissions, content lifecycle, expenditure, and policy files are original demonstration contracts. Amounts are whole demonstration dollars. They are not Microsoft prices and not employer figures.

`kinfield-evidence-2` keeps the evidence-1 seeds and entity identifiers. It adds a lifecycle contract because scan results do not provide a reliable model created date. Governance exceptions and approved external administrators are effective-dated. Empty Graph license-details responses are generated only for users whose fictional population record is unlicensed. Recovered 15 Aug activity is generated from the same activity method and stored separately from the original missing extract.

`kinfield-evidence-3` keeps those identifiers and seeds. It assigns deterministic creation dates across the content lifecycle, including content older than one year, and records two background-report deletions. The evidence-1 and evidence-2 manifests remain under `fixtures/kinfield/history/`. The evidence-2 generator snapshot remains under `generation/history/kinfield-evidence-2/`.

`kinfield-evidence-4` keeps the evidence-3 identifiers, seeds, and creation dates. It adds documented consumption operations beyond report views and records maintenance, authoring, publishing, and administrative events that do not reset inactivity. The evidence-3 generator snapshot remains under `generation/history/kinfield-evidence-3/`.

Prompt 26B received implementation authorization for the independently designed Platform Scoring Engine. That authorization is not an independent legal determination and is not legal clearance.

`kinfield-score-1` is original illustrative demonstration policy. Curves, weights, grade boundaries, and critical caps were taken from the approved Prompts 23B and 23C. They were not copied from an employer scoring implementation. Scoring reads Gold actuals and does not change the evidence generator.

## Analytical dependencies

| Package | Version used | License | Reason |
| --- | --- | --- | --- |
| DuckDB | 2.0.1 | MIT | Query Parquet analytical tables during independent validation. |
| PyArrow | 26.0.1 | Apache-2.0 | Write and read Parquet analytical tables. |

The ingestion framework still runs without these packages. KPI actuals follow the approved contracts and the targeted corrections. They are not employer formulas.

## Semantic model

The Power BI model imports CSV exports generated from the Gold analytical and scoring tables. Official measures read stored scores. The interactive scenario layer interpolates the imported `kinfield-score-1` curve points and does not replace official results. Inventory Hygiene diagnostics import assessment-relative Gold facts built from the same fictional Kinfield evidence and original KPI contracts. Power BI Desktop and the local Modeling MCP were used only against the personal demonstration project. No tenant publish, employer workspace, or live service connection was used.

The public `DataFolder` placeholder is `C:/path/to/powerbi-portfolio/projects/platform-intelligence/sample-data/`. Independent development does not establish legal clearance.

## Public portfolio assets

DE-04P public demonstration assets are generated from this repository's catalog, coverage matrix, and local simulator executions. They use fictional tenant identifiers and do not include credentials or live Microsoft responses.

## Original design choices

- JSON configuration instead of YAML, so the project does not add a parser dependency.
- One transport method, `send(request) -> response`. Ingestion does not import fixture internals.
- Local files for Bronze. No database and no lakehouse in this phase.
- Analytical tables are Parquet written by Python. DuckDB checks those tables. The ingestion package does not import DuckDB or PyArrow.
- A logical checkpoint commit happens only after the manifest file is written and only when the extraction is complete.
- Identical observation window and payload hash is one logical extraction. A different payload for the same window is another historical snapshot.
