# Source catalog integration

DE-03 begins the transition from `config/sources.json` to `source-catalog-1`. The catalog is not yet the sole executable registry.

## Catalog responsibilities after DE-03

The catalog now drives or constrains:

- source resolution for the shared API client
- endpoint method, base URL, and path
- API family and token audience
- unattended eligibility
- Preview restrictions
- unsupported source rejection

`validate-catalog` checks catalog validity and compares catalog definitions with the legacy registry. Path placeholders such as `{group_id}` and `{groupId}` are treated as an explicit compatibility mapping.

## Legacy registry responsibilities

`config/sources.json` still owns:

- current extraction strategies
- smoke parameters
- source groups
- supplementary file paths
- evidence-4 replay execution

Discovery, fan-out, scheduling, dependencies, and extraction orchestration remain DE-04 work. The legacy registry will be retired only after compatibility and regression validation.

## Preview and unsupported sources

`fabric.admin_items` and `powerbi.admin_unused_artifacts` are disabled by default.

`graph.license_details` and `powerbi.gateways` are rejected for unattended execution on the new path. Evidence-4 replay still uses the historical fixture registry.
