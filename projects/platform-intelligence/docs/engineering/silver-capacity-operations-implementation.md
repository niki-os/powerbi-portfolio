# Silver capacity operations implementation

Capacity operational evidence resolves to existing capacity identities. Historical workspace placement remains on `workspace_capacity_assignment`.

`capacity_utilization_observation` preserves source grain and operation-count units: eligible, delayed, and rejected operations. Observed zero delay is distinct from missing telemetry. Missing telemetry is stored with null counts and completeness `missing`. Non-reconciling operation counts are quarantined.

Supplementary capacity metrics are not represented as live Microsoft telemetry. Idle, healthy, saturated, unused-cost, and efficiency classifications remain Gold responsibilities.
