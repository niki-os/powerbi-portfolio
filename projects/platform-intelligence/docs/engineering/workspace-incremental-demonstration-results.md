# Workspace incremental demonstration results

This is a focused portfolio demonstration of workspace discovery and scanning. It is not an enterprise performance benchmark.

## Configuration

- Tenant size: demo
- Seed: 20261229
- Evaluation time for the full scan: 2026-12-15T12:00:00Z
- Eligible workspaces: 6
- Modified workspaces after the full scan: 1
- Demonstration scanner batch size: 2
- Documented scanner batch limit: 100
- Sources in scope: `powerbi.modified_workspaces` and `powerbi.workspace_scanner`
- Generator: `tools/generate_portfolio_assets.py`
- Recorded asset: `docs/assets/platform-intelligence/workspace-incremental-comparison.json`

The comparison uses equivalent acquisition responsibilities. It does not compare a complete tenant run with a narrow incremental scan.

## Measured results

| Measurement | Full scan | Incremental scan |
| --- | --- | --- |
| Discovery requests | 1 | 1 |
| Scanner submissions | 3 | 1 |
| Polling requests | 6 | 2 |
| Result retrieval requests | 3 | 1 |
| Total requests in this scope | 13 | 5 |
| Workspaces scanned | 6 | 1 |
| Scanner batches | 3 | 1 |
| Local duration, seconds | 0.19 | 0.107 |
| Completeness | complete | complete |

The incremental scan rescanned only workspace `3152c861-3637-3245-b441-7dcc35ff534e`.

## Limitations

- Durations describe one small local run.
- Unrelated permission, activity, and other independently scheduled sources are not assumed skippable because a workspace is unchanged.
- Activity overlap is a separate trade-off. The committed DE-04 scenario recorded 6 requests for full activity acquisition and 7 requests for incremental overlap acquisition.
