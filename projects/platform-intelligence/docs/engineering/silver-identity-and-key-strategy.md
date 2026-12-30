# Silver identity and key strategy

Status: proposed DE-06A design.

## Identity kinds

| Kind | Example |
| --- | --- |
| Tenant identity | `tenant_id` |
| Source-system identity | source identifier such as `workspace_id` |
| Resource identity | tenant-scoped source identifier plus resource type |
| Logical entity identity | deterministic `workspace_key`, `report_key`, `model_key` |
| Historical version | observation row keyed by entity and `source_observation_id` |
| Source observation identity | Bronze `source_observation_id` |
| Relationship identity | observation-scoped relationship key |
| Operational event identity | source event identifier plus tenant |

Display names are not stable identities.

## Deterministic keys

Recommended pattern:

```text
workspace_key = hash(tenant_id, "workspace", workspace_id)
report_key = hash(tenant_id, "report", report_id)
model_key = hash(tenant_id, "semantic_model", model_id)
page_key = hash(report_key, page_name)
visual_key = hash(page_key, visual_name)
table_key = hash(model_key, table_name)
column_key = hash(table_key, column_name)
measure_key = hash(table_key, measure_name)
```

Object identifiers are not assumed globally unique across tenants or artifact types.

## Subartifact identity

POC 3 confirmed that the fictional Sales Performance definition uses page name `salespage000000000001` and visual name `cardrevenue000000001`. The shared model uses table `Sales`, measure `Revenue`, and column `Amount`. No immutable Microsoft measure identifier was present.

Where immutable identifiers are unavailable:

- Use parent-scoped names.
- Record identity confidence.
- Preserve source-specific identifiers.
- Preserve version-specific identity.
- Do not claim rename continuity without evidence.
- Do not use positional order alone.

## Demonstrated cases

| Case | Proposed behavior |
| --- | --- |
| Workspace rename | Same `workspace_key`. New observation with the new name |
| Report rename | Same `report_key`. New observation |
| Model rename | Same `model_key`. New observation |
| Report movement | Same `report_key` if the report identifier is stable. Workspace context is historical |
| Page display-name change | Same `page_key` if definition `page_name` is unchanged |
| Visual repositioning | Same `visual_key`. Position lives on the observation |
| Measure rename without immutable identity | New `measure_key`. Do not infer continuity |
| Column deletion and recreation | New observation history. Recreated name may reuse the parent-scoped key only if the name is the documented identity |
| Duplicate names in different models | Distinct keys because the parent model differs |
| Conflicting source identifiers | Preserve both observations and record a conflict |

## Unresolved cases

- Measure or column rename without lineage tags or immutable identifiers.
- Scanner and definition identifiers that disagree.
- Resources recreated with a new source identifier.
- Cross-tenant identifier collisions if tenant context is missing.

These remain unresolved rather than guessed.
