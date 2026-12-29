# Source catalog integration

DE-04 completed the cutover of new ingestion to `source-catalog-2`.

## Catalog responsibilities after DE-04

The executable catalog drives:

- source eligibility and Preview restrictions
- endpoint routing and token audience
- extraction strategy and required parameters
- dependencies and fan-out
- checkpoint strategy
- rate-limit policy references
- Core and Extended profile membership

`validate-catalog` checks catalog-1, the historical compatibility comparison, and catalog-2.

## Legacy registry responsibilities

`config/sources.json` remains available only to reproduce historical smoke and evidence-4 execution. It is not the active registry for new ingestion runs.

## Preview and unsupported sources

`fabric.admin_items` and `powerbi.admin_unused_artifacts` remain disabled by default and are enabled only by the Extended profile.

`graph.license_details` and `powerbi.gateways` remain unsupported for unattended execution.
