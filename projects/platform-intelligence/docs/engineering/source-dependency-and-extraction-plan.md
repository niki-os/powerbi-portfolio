# Source dependency and extraction plan

Documentation access date: 29 December 2026.

This plan defines discovery, fan-out, extraction strategy, scheduling, and checkpoints. DE-02 does not implement the runner, fan-out engine, or new schedules.

Catalog: `config/contracts/source-catalog-1.json`.

## Discovery architecture

The shared engine must inventory an environment without hardcoded fictional identifiers.

```text
Root sources
  fabric.admin_workspaces
  powerbi.modified_workspaces
  powerbi.capacities
  powerbi.activity_events
  powerbi.refreshables
  graph.users
  graph.groups
  graph.service_principals
  graph.subscribed_skus
  fabric.tenant_settings
  powerbi.admin_datasets / reports / dataflows   (proposed tenant lists)
  supplementary policy and external evidence

Dependent sources
  powerbi.workspace_scanner          <- workspace ids
  powerbi.workspace_access           <- workspace ids
  fabric.items                       <- workspace ids, plus viewer role
  powerbi.admin_datasources          <- dataset ids
  powerbi.admin_dataset_users        <- dataset ids
  powerbi.admin_report_users         <- report ids
  powerbi.refresh_history            <- workspace + dataset ids, plus Write permission
  powerbi.admin_dataset_dataflow_links <- workspace ids
  graph.group_members                <- group ids
  graph.group_transitive_members     <- group ids
  graph.user_license_assignments     <- user inventory / $select projection
```

## Fan-out rules

| Parent | Child | Batch / eligibility | Failure behavior |
| --- | --- | --- | --- |
| Modified workspaces or Fabric admin workspaces | Scanner | 1 to 100 workspace ids | A failed parent is not an empty tenant |
| Workspace inventory | Workspace users, Fabric items, dataflow links | One workspace per request unless the API documents otherwise | Skip is unavailable, not empty |
| Dataset inventory | Datasources, dataset users, refresh history | One dataset per request | Permission failure is unavailable |
| Report inventory | Report users | One report per request | Same |
| Group inventory | Members and transitive members | One group per request | Same |
| Capacity inventory | Capacity telemetry adapters | Per capacity where the export requires it | Missing telemetry is unavailable, not zero utilization |

Partial parent inventory: children may run only for discovered ids, and the run completeness must record that the parent was partial. Children must not invent missing parents.

## Ordering

1. Root identity, workspace, capacity, and tenant-setting sources.
2. Tenant content lists.
3. Scanner batches.
4. Per-resource access, items, datasources, and refresh detail.
5. Group membership after groups.
6. License projection after or with users.
7. Supplementary evidence can load independently, but analytical completeness still requires it where a KPI contract says so.

## Extraction strategies

| Strategy | Sources |
| --- | --- |
| Full inventory snapshot | Fabric workspaces, capacities, Graph users/groups/SKUs, admin content lists, tenant settings |
| Incremental change discovery | Modified workspaces with `modifiedSince` after the first full scan |
| Time-window extraction | Activity events, one UTC day |
| Per-resource extraction | Access, items, datasources, refresh history, group members |
| Asynchronous scan | Workspace scanner |
| Append-only events | Capacity overview events |
| Effective-dated configuration | Policy and supplementary files |
| Historical backfill | Activity within 28 days; refresh history within documented retention; no capacity-event backfill |

Not every API supports incremental extraction. Full snapshots remain the default for current-state inventory.

## Scheduling defaults

These are configurable framework defaults, not universal production requirements.

| Source class | Default frequency | Checkpoint | API constraint | Framework decision |
| --- | --- | --- | --- | --- |
| Activity events | Daily, after UTC day close, with late-arrival overlap | UTC day | 28-day retention; 200/hour | Re-extract the previous day once to catch late events |
| Scanner | Daily incremental after first full scan | Scan start time | `modifiedSince` 30 minutes to 30 days; 30 modified-workspace requests/hour | Full scan if the watermark is older than 30 days |
| Inventory snapshots | Daily | Snapshot id | Per-API hourly caps | Periodic full reconciliation even if incremental discovery exists |
| Per-resource access and items | Daily | Parent id | 200/hour for group users | Pace fan-out |
| Refreshables | Daily | Snapshot | `$top` required; 200/hour | Separate from per-dataset history |
| Refresh history | Daily where permitted | Dataset id | Latest 60 by default | Do not treat missing Write permission as empty history |
| Graph identity | Daily | Snapshot or delta later | Graph throttling | Membership fan-out is the volume driver |
| Tenant settings | Weekly | Snapshot | 25/minute | Configuration changes slowly |
| Capacity events | Continuous | Event id | No historical backfill | Start collection before analysis is needed |
| Supplementary policy | As provided | File checksum | None | Missing file is unavailable |

## Watermarks, overlap, deletion, recovery

- Activity watermark: last complete UTC day. Overlap one day. Late events after the first extract require restatement rules in a later phase.
- Scanner watermark: last successful scan start. If older than 30 days, fall back to a full modified-workspaces call.
- Snapshot sources: deletion is detected by absence from a later complete snapshot, not by a failed extract.
- Refresh history: older executions disappear from the default 60-entry window. Continuous capture is required for monthly KPIs.
- Recovery: a failed source does not advance its checkpoint. Sibling sources remain committed. DE-04 implements this; DE-02 only specifies it.

## Incomplete versus empty

| Observation | Meaning |
| --- | --- |
| HTTP success and empty collection | Complete empty, if paging finished |
| HTTP success and unfinished continuation | Partial |
| 401/403/404/5xx/timeout | Unavailable |
| Source disabled or Preview not enabled | Unsupported or not applicable for that run |
| Parent inventory failed | Dependent source not applicable or unavailable, never empty success |
