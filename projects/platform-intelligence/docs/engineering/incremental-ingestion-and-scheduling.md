# Incremental ingestion and scheduling

## Full ingestion

A full run resolves eligible sources, discovers root resources, generates dependent tasks, persists original responses, records completeness, and establishes checkpoints for complete scopes. Full means complete within the documented acquisition scope and retention window.

## Incremental strategies

| Source class | Strategy |
| --- | --- |
| Modified workspaces | `modifiedSince` watermark with a 30-minute minimum and 30-day maximum |
| Scanner | Scan only workspaces returned by incremental discovery |
| Activity events | UTC day windows with a one-day overlap default |
| Inventory and membership | Periodic snapshots |
| Supplementary evidence | Effective-dated file intake |

Absence from an incremental modified-workspace response is not treated as deletion. Scenario D modified one workspace, rediscovered only that workspace, and rescanned only that workspace.

## Activity overlap

Scenario E collected a late-arriving event inside the overlap window. Overlapping raw responses were preserved. A repeated incremental observation was recorded as `duplicate`. Downstream Silver remains responsible for business-event deduplication.

## Retention

Activity windows older than 28 days are `unavailable`. Scenario O requested 2026-11-05 and preserved the newer checkpoint.

## Scheduling

Scheduling defaults are executable evaluation rules, not a background scheduler. Evaluation time is injectable. Demonstration commands run on demand. Persistent scheduling, notifications, and dashboards remain DE-08.
