# Portfolio demonstration assets

Public website assets live in `docs/assets/platform-intelligence/`. They are generated from the authoritative catalog, the acquisition coverage matrix, committed DE-04 evidence, and a focused Python execution.

## Regeneration

From `projects/platform-intelligence`, with the project environment active:

```text
python tools/generate_portfolio_assets.py
```

The generator writes sanitized JSON into the repository `docs/assets/platform-intelligence/` directory. It uses a fresh runtime directory so a previous run cannot turn the comparison into duplicate or blocked tasks.

## Assets

| File | Source | Purpose |
| --- | --- | --- |
| `source-catalog.json` | `config/contracts/source-catalog-2.json` and `acquisition-coverage-matrix.md` | Catalog explorer |
| `simulator-playground.json` | Actual simulator calls | Scanner, pagination, and authorization demonstrations |
| `core-run-summary.json` | `docs/engineering/de04-evidence/scenario-a-summary.json` | Ingestion explorer |
| `core-run-plan.json` | `docs/engineering/de04-evidence/scenario-a-plan.json` | Pre-discovery plan |
| `scenario-results.json` | `docs/engineering/de04-evidence/scenario-results.json` | Validation measurements |
| `interrupted-pagination-recovery.json` | DE-04 recovery evidence | Recovery demonstration |
| `workspace-incremental-comparison.json` | Focused Python execution | Full versus incremental workspace scan |

## Browser boundary

The browser replays recorded JSON. It does not execute the Python ingestion engine or contact Microsoft APIs. JSON viewers keep raw payloads collapsed until requested.

## Sanitization

Generated assets omit credentials, real tenant identifiers, and local filesystem paths. Fictional workspace identifiers from the deterministic tenant are retained because they are demonstration identifiers.

## Later releases

DE-07P should regenerate these assets from the then-current catalog and evidence rather than editing metric values by hand.
