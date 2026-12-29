# DE-04 validation results

Validation used fictional tenant state, the stateful simulator, and independent expectations from generated tenant inputs. No Microsoft endpoint was contacted.

## Focused automated tests

`tests/unit/test_ingestion.py`: 21 passed.

Covered catalog migration, planning, discovery, fan-out, scanner batching, incremental workspace extraction, activity overlap, pagination recovery, scanner recovery, checkpoint reconciliation, throttling, failure isolation, restricted visibility, Preview isolation, profiles, idempotency, retention, unsupported sources, rate limiting, retry classification, concurrency, and supplementary intake.

## Scenarios A-S

| Scenario | Result | Actual |
| --- | --- | --- |
| A Full tenant discovery | Passed | 6 workspaces discovered. 66 requests. 51 tasks. Run `partial_success` because restricted resources were unauthorized. |
| B Scanner batching | Passed | Test batch size 2 produced 3 jobs. All 6 workspaces reconciled. Documented limit remains 100. |
| C Dependency fan-out | Passed | Membership and workspace-access task resources matched discovery identifiers. |
| D Incremental workspace extraction | Passed | Only the modified workspace was rediscovered and rescanned. Watermark `2026-12-15T13:00:00Z`. |
| E Activity overlap | Passed | Late event collected. Incremental rerun `duplicate`. Full 6 requests, incremental 7 requests. |
| F Interrupted pagination | Passed | Checkpoint remained unset until resume completed Graph users. |
| G Interrupted scanner | Passed | First batch was not resubmitted. Resume completed remaining batches. |
| H Checkpoint interruption | Passed | Resume reconciled committed capacity evidence and advanced the checkpoint. |
| I Transient throttling | Passed | `Retry-After` 2 honored. Capacity acquisition completed. |
| J Persistent failure isolation | Passed | Groups failed, members blocked, capacities complete. Run `partial_success`. |
| K Restricted visibility | Passed | Five datasets unauthorized. None recorded as `complete_empty`. |
| L Optional Preview failure | Passed | `fabric.admin_items` failed. Capacities completed. |
| M Core versus Extended | Passed | Extended added the two Preview sources. Scores were not compared. |
| N Idempotent rerun | Passed | Same observation `duplicate`. Later snapshot `complete`. |
| O Backfill retention | Passed | 2026-11-05 `unavailable`. Newer checkpoint preserved. |
| P Catalog cutover | Passed | New ingestion did not use the legacy registry. Replay command remains. |
| Q Concurrency | Passed | Sequential 0.379s, concurrent 0.197s, same 8-user coverage. |
| R Enterprise transport | Passed | Loopback host `127.0.0.1`. Mocked enterprise authentication. |
| S Historical baseline | Passed in isolated reproduction | See evidence-4 section. |

Sanitized evidence: [de04-evidence](de04-evidence/).

## Regression

`tests/unit` and `tests/integration`: 101 passed.  
`tests/analytics`, `tests/scoring`, and `tests/test_powerbi_export.py`: 50 passed.

## Evidence-4 baseline

Executed in isolated copy `%TEMP%\de04-baseline-project` with committed expected-contract files. Primary checkout dirty expected contracts were not used.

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

- Demonstration execution used the in-process simulator.
- Enterprise HTTP was loopback-only.
- Restricted workspace resources make a complete Core run `partial_success`.
- Tenant-state evidence is not the official analytical baseline.
- Comprehensive Bronze redesign remains DE-05.
