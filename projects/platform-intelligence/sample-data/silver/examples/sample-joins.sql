-- Example L. Repository sample exploration using published CSV files.
-- Run from projects/platform-intelligence/sample-data/silver.

SELECT w.workspace_id, o.workspace_name, o.capacity_id, c.capacity_id AS capacity_native_id
FROM read_csv_auto('inventory/workspace.csv') w
JOIN read_csv_auto('inventory/workspace_observation.csv') o ON o.workspace_key = w.workspace_key
LEFT JOIN read_csv_auto('inventory/capacity.csv') c ON c.capacity_id = o.capacity_id
ORDER BY w.workspace_id, o.source_id;

SELECT w.workspace_id, a.artifact_id, o.artifact_name, a.artifact_type
FROM read_csv_auto('inventory/artifact.csv') a
JOIN read_csv_auto('inventory/artifact_observation.csv') o ON o.artifact_key = a.artifact_key
JOIN read_csv_auto('inventory/workspace.csv') w ON w.workspace_key = o.workspace_key
ORDER BY w.workspace_id, a.artifact_type;

SELECT p.principal_id, p.principal_type, m.membership_kind, m.member_principal_id
FROM read_csv_auto('identity/directory_principal.csv') p
JOIN read_csv_auto('identity/group_membership_observation.csv') m ON m.group_principal_key = p.principal_key
ORDER BY p.principal_id, m.membership_kind;

SELECT w.workspace_id, r.principal_id, r.workspace_role, p.principal_type
FROM read_csv_auto('access/workspace_role_assignment.csv') r
JOIN read_csv_auto('inventory/workspace.csv') w ON w.workspace_key = r.workspace_key
LEFT JOIN read_csv_auto('identity/directory_principal.csv') p ON p.principal_key = r.principal_key
ORDER BY w.workspace_id, r.principal_id;

SELECT a.artifact_id, p.principal_id, p.access_right, p.evidence_source
FROM read_csv_auto('access/artifact_permission_assignment.csv') p
JOIN read_csv_auto('inventory/artifact.csv') a ON a.artifact_key = p.artifact_key
ORDER BY a.artifact_id, p.principal_id;
