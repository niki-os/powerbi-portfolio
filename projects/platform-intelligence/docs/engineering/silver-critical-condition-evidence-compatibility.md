# Critical-condition evidence compatibility

Critical-condition definitions were not changed. Caps were not calculated or applied.

## Required evidence

| Critical condition | Required Silver evidence | Historical availability | Compatibility |
| --- | --- | --- | --- |
| Historically open severity-one incidents | `incident` and `incident_observation` with severity, status, opened and resolved times | 20 incident observations; 1 severity-one; 1 open | Compatible |
| Applicable rejected operation counts | `capacity_utilization_observation.rejected_operations` and completeness | 24,480 telemetry rows; rejected-operation sum 180 | Compatible |
| Continuous production gateway outage | `gateway_availability_interval` with interval state and times | 12,432 intervals; 22 unavailable intervals | Compatible |
| Unauthorized guest administrator in governed production workspaces | Workspace role, principal type, workspace classification, approved external admin workspace scope and effective dates | 2,189 role rows; 1,020 Admin roles; approved admin scoped to workspace `bfa6e158-2f7f-52fa-b4c7-fdd8c4e458ee` from 2026-04-01 | Compatible with documented source limitations |

## Approved administrator limitations

Historical approved-admin evidence supplied principal, workspace, and effective start. It did not supply approval status, role scope, or effective end. Silver preserves those missing values as null. Gold must treat missing approval status as unknown rather than as approved or unauthorized without applying the existing contract rules.

Historical workspace role observations contain principal types `User` and `Group`. Guest classification, if required by the existing critical-condition contract, must use directory principal evidence rather than an inferred role flag.

## Completeness

Missing incident, telemetry, gateway, access, or approval evidence remains distinct from a negative observation. Completeness records are not used as storage for restored business attributes.

## Remaining incompatibility

No remaining Silver defect blocks critical-condition evidence supply. Gold remains responsible for evaluating the conditions. Production Gold remains on legacy Silver until a later approved cutover.
