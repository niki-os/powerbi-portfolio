# Tenant discovery and fan-out

## Discovery

Root sources discover workspaces, capacities, users, groups, datasets, and reports through simulated API calls. The Core demonstration does not require predefined Kinfield workspace, dataset, report, capacity, or group identifiers.

Discovery distinguishes complete inventory, successful empty inventory, partial inventory, restricted inventory, failed inventory, unsupported inventory, and optional sources that are not enabled. A failed or restricted discovery is not treated as proof that resources do not exist.

## Dependencies

Dependencies come from catalog-2. The planner validates unknown parents and cycles before execution. Independent sources continue after an unrelated failure. Partial parent discovery can still extract known resources, and parent coverage remains incomplete.

## Fan-out

Implemented fan-out:

- Modified or Fabric workspaces to workspace access
- Discovered workspaces to scanner batches
- Discovered workspaces to Fabric items
- Discovered datasets to refresh history
- Discovered groups to direct and transitive members
- Extended profile workspaces to unused artifacts

Task identifiers are derived from discovery responses. Scenario C confirmed that membership and workspace-access task resources matched the generated tenant identifiers.

## Identity

Logical task identity includes source, tenant-independent resource or batch, window, mode, catalog version, profile, and observation time. Duplicate logical tasks for the same observation are not created. Resource tasks are generated in deterministic identifier order.
