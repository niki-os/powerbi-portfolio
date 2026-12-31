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

-- Example L. Current report pages
SELECT * FROM current_report_pages ORDER BY report_id, page_order;

-- Example M. Current report visuals
SELECT * FROM current_report_visuals ORDER BY report_id, page_name, visual_name;

-- Example N. Direct visual field references
SELECT * FROM direct_visual_field_references ORDER BY visual_name, query_ref;

-- Example O. Current semantic model tables
SELECT * FROM current_semantic_model_tables ORDER BY model_id, table_name;

-- Example P. Current measures without restricted expression text
SELECT * FROM ordinary_measure_inventory ORDER BY table_name, measure_name;

-- Example Q. Model relationships
SELECT * FROM model_relationship_inventory ORDER BY relationship_name;

-- Example R. Structural completeness and unsupported constructs
SELECT * FROM structural_completeness ORDER BY scope_kind, scope_key;
SELECT * FROM unsupported_constructs ORDER BY source_observation_id;

-- Example S. Current report-model bindings
SELECT * FROM current_report_model_bindings ORDER BY report_key;

-- Example T. Cross-workspace bindings
SELECT * FROM cross_workspace_bindings;

-- Example U. Direct expression dependencies
SELECT * FROM direct_expression_dependencies ORDER BY owner_object_key, target_reference;

-- Example V. Unresolved lineage references
SELECT * FROM unresolved_lineage_references ORDER BY reference_kind, target_reference;

-- Example W. Source conflicts
SELECT * FROM source_conflicts ORDER BY attribute_name, entity_key;

-- Example X. Workspace capacity assignments
SELECT * FROM workspace_capacity_assignments ORDER BY workspace_key, evidence_availability_at;
