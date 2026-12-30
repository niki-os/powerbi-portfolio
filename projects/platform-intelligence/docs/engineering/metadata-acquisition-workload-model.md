# Metadata acquisition workload model

Research date: 29 December 2026.

These scenarios are hypothetical planning cases. They are not measured enterprise benchmarks or employer statistics. Documented limits are separated from modeling assumptions. Average response sizes, execution times, and throughput are not invented.

Related documents: [interface assessment](metadata-interface-assessment.md), [implementation plan](DE-04.1-implementation-plan.md).

## Documented limits

| Interface | Documented limit |
| --- | --- |
| Modified workspaces | 30 requests/hour; `modifiedSince` 30 minutes to 30 days |
| Scanner getInfo and scanResult | 500 requests/hour; 16 simultaneous scans; 1 to 100 workspaces per scan |
| Scanner scanStatus | 10,000 requests/hour; recommended poll interval 30 to 60 seconds |
| Admin reports and datasets | 50 requests/hour or 5 requests/minute per tenant |
| Fabric admin workspaces | 200 requests/hour; 10,000 records per page |
| Fabric admin domains | 25 requests/minute per principal |
| Fabric Get Report or Semantic Model Definition | 200 calls/minute API limit; 500 calls/minute platform quota |
| Activity events | 200 requests/hour; 28-day retention |

## Modeling assumptions

- Full scanner acquisition uses batches of 100 workspaces.
- Each scan requires one submit, at least one status poll, and one result. Poll count is unknown without measurement. The model uses a planning assumption of two status polls per scan, which is not a measured value.
- Incremental scanner volume assumes 10 percent of workspaces changed. That percentage is an assumption, not an observation.
- Definition acquisition is one getDefinition call per report or model, plus possible long-running-operation polls. Poll overhead is unknown.
- Get Pages, if later approved, is one call per report.
- XMLA is one connection per semantic model.
- Current inventory sources other than scanner are omitted from the tables below except where they dominate.

## Illustrative request volumes

| Scenario | Workspaces | Reports | Semantic models | Scanner batches | Full scanner logical operations | Incremental scanner batches at 10% change | Report definition calls | Model definition calls | Get Pages calls | XMLA connections |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Small | 100 | 500 | 200 | 1 | 1 modified + 1 submit + 2 polls + 1 result = 5 | 1 batch, about 5 operations | 500 | 200 | 500 | 200 |
| Medium | 1,000 | 10,000 | 3,000 | 10 | 1 + 10 submits + 20 polls + 10 results = 41 | 1 batch if 100 workspaces changed | 10,000 | 3,000 | 10,000 | 3,000 |
| Large | 5,000 | 50,000 | 15,000 | 50 | 1 + 50 submits + 100 polls + 50 results = 201 | 5 batches | 50,000 | 15,000 | 50,000 | 15,000 |

Scanner full-scan volume stays within the documented 500 getInfo and scanResult hourly limits for these scenarios if scans are serialized or limited to 16 concurrent scans. Definition fan-out is the dominant cost. At 200 definition calls per minute, 50,000 report definitions would require at least 250 minutes if every call counted against that API limit and no other Fabric calls shared the quota. That is a lower-bound planning calculation from documented limits, not a measured runtime.

## Sources most likely to dominate cost

1. Report definition fan-out
2. Semantic model definition fan-out
3. XMLA per-model connections
4. Get Pages per-report fan-out
5. Scanner result payload size, which is unmeasured

## Scheduling recommendations

- Daily: inventory, scanner of modified workspaces, activity, refresh, Graph, Fabric workspace and item listing.
- Change-driven: report and semantic model definitions, using modified timestamps plus content hashes. Do not assume `modifiedSince` captures every definition change until validated.
- Periodic reconciliation: full scanner and definition hash comparison.
- Optional and separately scheduled: XMLA and specialized Fabric definitions.

Do not retrieve every report and semantic model definition daily when change-driven acquisition is feasible. Do not skip completeness checks because a change signal was empty.

## Measurements needed later

- Scanner result payload size with and without schema and expressions
- Definition payload size by format
- Long-running-operation poll counts
- Actual modified-workspace capture of report and model edits
- Throttling behavior under mixed Fabric inventory and definition traffic
