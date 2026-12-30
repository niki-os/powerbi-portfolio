# Silver core inventory implementation

Tenant, capacity, workspace, artifact, report, and semantic model identities are standardized from persisted Bronze evidence.

Scanner payloads without a `workspaces` array are skipped. Nested Scanner tables, measures, and expressions are not parsed.

Fabric workspace inventory is preferred for workspace name. Scanner inventory supplies capacity placement when Fabric workspace payloads omit `capacityId`. A missing capacity identifier is not treated as shared capacity.

Reports and semantic models keep native identifiers for DE-06C. Cross-workspace `dataset_id` and `dataset_workspace_id` values are preserved on `report_observation`. Full binding resolution remains DE-06D.

Dashboards and dataflows discovered by Scanner are retained as artifacts.
