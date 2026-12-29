# DE-03 validation results

Validation date: 29 December 2026.  
Starting commit: `a28af00c2b58c22d1c5a2263103128b9de331ca1`.

These results distinguish simulated execution, mock-tested enterprise components, independently authored expectations, and live Microsoft execution. No live Microsoft endpoint was contacted.

## Focused tests

| Suite | Result |
| --- | --- |
| `tests/unit/test_communication.py` plus retry, extraction, config, and catalog tests | 63 passed |
| All `tests/unit` | 70 passed |
| `tests/integration` and supplementary tests | 17 passed |
| `validate-catalog` | Passed. 49 sources |

Independent expectations used generated tenant-state identifiers, documented status codes, and local HTTP responses. Tests did not treat simulator internals as the only oracle.

## Demonstration scenarios

| Scenario | Result | Notes |
| --- | --- | --- |
| A Successful activity extraction | Passed | 6 event ids, 3 pages, persisted complete, no `lastResultSet` |
| B Scanner batch isolation | Passed | Returned only the requested workspace |
| C Incremental workspace discovery | Passed | `modifiedSince` returned 2 of 3 workspaces |
| D Token audience isolation | Passed | Power BI token rejected by Graph with 401; Graph token succeeded |
| E Throttling recovery | Passed | One 429, then committed complete extraction |
| F Authorization restriction | Passed | HTTP 403, not an empty success |
| G Optional Preview source | Passed | Disabled 404, enabled 200, core capacities 200 |
| H Unsupported source | Passed | `graph.license_details` and `powerbi.gateways` rejected for unattended execution |
| I Enterprise HTTP transport | Passed | Local loopback HTTP 200, origin `enterprise_http` |
| J License assignment acquisition | Passed | `assignedLicenses` and subscribed SKUs returned; KPI unchanged |
| K Historical reproducibility | Passed in scenario runner as evidence-4 availability; analytical baseline recorded separately |

## Evidence-4 baseline

Executed in isolated copy `C:\Users\Niki2\AppData\Local\Temp\de03-baseline-project` with committed expected-contract files. Primary checkout dirty expected contracts were not used.

| Step | Result |
| --- | --- |
| Generate | `activity=19932 refreshes=2881 snapshots=44` |
| Validate evidence | Passed |
| Replay | `manifests=4423 incomplete=0 snapshots=44` |
| Recover activity | Day `2026-08-15` complete |
| Build analytics | `silver_activity=19997 kpi_rows=176` |
| Run assessments | `kpi_scores=176 subjects=48 platforms=8 critical=32 opportunities=171` |
| Independent analytics validation | Passed, 176 combinations |
| Inventory Hygiene validation | Passed, 8 assessments |
| Scoring validation | Passed, 484 checks |
| December official platform score | `71.64272297979521` |

No genuine evidence-4 regression was observed.

## Limitations

- Enterprise authentication was mock-tested. No real token was acquired.
- HTTP transport was tested against local endpoints only.
- Several catalog endpoints remain deferred and fail explicitly if called.
- New extractors were not built for every newly simulated source.
- Legacy fixture replay still emits `lastResultSet` so evidence-4 remains reproducible.
- Tenant-state evidence is not the official analytical baseline.
