-- Example A. Workspace inventory
SELECT workspace_id, workspace_name, workspace_type, workspace_state, capacity_id, source_id, completeness_status
FROM current_workspace_inventory
ORDER BY workspace_name;

-- Example B. Current artifact inventory: one reconciled row per artifact identity with inventory observations.
-- The metadata baseline has 25 artifact identities and 81 artifact observations.
-- current_artifact_inventory returns identities that have inventory observations.
-- artifact_observation_inventory returns historical observation rows.
SELECT workspace_key, artifact_id, artifact_type, artifact_name, name_source_id, reconciliation_status
FROM current_artifact_inventory
ORDER BY artifact_type, artifact_name;

-- Example B2. Artifact observation history
SELECT w.workspace_id, a.artifact_id, o.artifact_name, a.artifact_type, o.source_observation_id, o.completeness_status
FROM artifact a
JOIN artifact_observation o ON o.artifact_key = a.artifact_key
JOIN workspace w ON w.workspace_key = o.workspace_key
ORDER BY w.workspace_id, a.artifact_type, o.artifact_name;

-- Example C. Capacity placement
SELECT * FROM workspace_capacity_placement ORDER BY workspace_id;

-- Example D. Directory principals
SELECT * FROM directory_principal_lookup ORDER BY principal_type, display_name;

-- Example E. Group membership
SELECT membership_kind, group_principal_key, member_principal_id, completeness_status
FROM group_membership_observation
ORDER BY membership_kind, member_principal_id;

-- Example F. Workspace access
SELECT w.workspace_id, r.principal_id, r.principal_key, r.principal_type, r.workspace_role
FROM workspace_role_assignment r
JOIN workspace w ON w.workspace_key = r.workspace_key
ORDER BY w.workspace_id, r.principal_id;

-- Example G. Artifact permissions
SELECT * FROM artifact_permissions ORDER BY artifact_id, principal_id;

-- Example H. Historical inventory at cutoff
SELECT workspace_key, workspace_name, source_id, evidence_availability_at
FROM workspace_observation
WHERE evidence_availability_at <= TIMESTAMP '2026-12-15 12:00:00+00'
ORDER BY workspace_key, evidence_availability_at;

-- Example I. Incomplete evidence
SELECT scope_kind, scope_key, completeness_status
FROM completeness_record
WHERE completeness_status <> 'complete'
ORDER BY completeness_status, scope_key;

-- Example J. Source conflicts
SELECT workspace_key, source_id, workspace_name, capacity_id
FROM workspace_observation
ORDER BY workspace_key, source_id;

-- Example K. Evidence traceability
SELECT w.workspace_id, o.workspace_name, l.source_observation_id, l.payload_id, l.source_id, l.origin
FROM workspace_observation o
JOIN workspace w ON w.workspace_key = o.workspace_key
JOIN evidence_lineage l ON l.lineage_id = o.lineage_id
ORDER BY w.workspace_id, o.source_id;
