# Portfolio publication claim register

Evidence basis: DE-04 commit `c8fde6d8dd2ffbea2eb251bf64d3f6a9f9015e71`, plus the DE-04P workspace comparison generated from that implementation.

| Public claim | Supporting source | Evidence | Validation type | Limitation | Page location |
| --- | --- | --- | --- | --- | --- |
| 49 source contracts | `config/contracts/source-catalog-2.json` | `validate-catalog` reported 49 executable sources | Catalog validation | Not 49 fully implemented integrations | Highlights, catalog |
| 17 fully executable, 2 restricted, 2 optional Preview, 15 supplementary, 2 external, 6 deferred, 3 simulator-only deferred extractors, 2 unsupported | `docs/engineering/acquisition-coverage-matrix.md` | Generated `source-catalog.json` status counts sum to 49 | Coverage classification | Simulator availability is not executable acquisition | Catalog explorer |
| 19 of 19 DE-04 scenarios passed | `docs/engineering/de04-evidence/scenario-results.json` | Scenarios A-S `passed: true`; rerun on the release worktree also passed | Simulated execution | Not the total test count for the project | Highlights, validation |
| 51 tasks, 66 requests, 2.875 seconds, partial_success, 10 unauthorized | `docs/engineering/de04-evidence/scenario-a-summary.json` and scenario measurements | Scenario A used demonstration batch size 2 | Simulated Core run | A later `demo-ingest --size demo` used catalog batch size 100 and recorded 51 tasks and 58 requests | Highlights, ingestion |
| Discovered 6 workspaces, 8 users, 2 groups, 6 datasets, 6 reports | Scenario A summary | Same discovery counts in the isolated `demo-ingest` reproduction | Simulated discovery | Fictional tenant only | Highlights, ingestion |
| 21 focused ingestion tests | `docs/engineering/DE-04-validation-results.md` | `tests/unit/test_ingestion.py` | Unit tests | Separate from other suites | Validation |
| 101 unit and integration tests | `docs/engineering/DE-04-validation-results.md` | DE-04 regression record | Unit and integration | Not recombined with other suites | Validation |
| 50 analytics, scoring, and export tests | `docs/engineering/DE-04-validation-results.md` | DE-04 regression record | Analytical regression | Historical evidence-4 path | Validation |
| Activity full 6 requests, incremental overlap 7 requests | Scenario E in `scenario-results.json` | `first_requests: 6`, `incremental_requests: 7` | Simulated incremental run | Overlap can increase requests | Incremental |
| Sequential 0.379s, concurrent 0.197s, 3 workers | Scenario Q | Same 8-user coverage | Local demonstration | Not an enterprise benchmark | Validation |
| Interrupted pagination left checkpoint unset until resume | `interrupted-pagination-recovery.json` | `checkpoint_before_resume: null`, resume complete | Recovery scenario | Graph users demonstration | Recovery |
| Scanner resume did not resubmit the first batch | Scenario G | `submits_before: 1`, `submits_after: 3` | Recovery scenario | Remaining batches were submitted after resume | Recovery |
| Throttling waits 2.0 and 2.0 | Scenario I | Recorded delays | Fault scenario | Two recorded sleeps, not a single invented wait | Recovery |
| Group failure isolated capacities | Scenario J | groups failed, members blocked, capacities complete, run partial_success | Failure isolation | Demonstration fault injection | Recovery |
| Workspace scan comparison 13 requests full, 5 incremental | `workspace-incremental-comparison.json` | 6 workspaces, batch size 2, one modified workspace | Focused local measurement | Workspace discovery and scanning only | Results |
| 62% fewer workspace scan requests | Same comparison | (13 - 5) / 13 = 61.5%, rounded to 62% | Focused local measurement | Not an enterprise performance claim | Hero, results |
| Enterprise HTTP mock validated on loopback | Scenario R | Hosts limited to 127.0.0.1 | Mock enterprise transport | Live Microsoft integration not performed | Disclosure, enterprise |
| Historical evidence-4 score reproduced | `DE-04-validation-results.md` | December official platform score `71.64272297979521` | Isolated historical reproduction | Not an output of the new tenant-state ingestion path | Scope |

The isolated reproduction discrepancy between 66 and 58 requests was investigated. Scenario A sets scanner batch size 2. The published CLI uses the catalog batch size 100. Task count, discovery counts, unauthorized count, and `partial_success` matched.
