-- Gold v2 DE-07B.1 exploration examples.
-- Candidate analytical outputs. These are not replacement official assessments.

-- 1. Historical inventory by workspace and artifact type
SELECT assessment_date, assessment_version, workspace_id, artifact_type, COUNT(*) AS item_count
FROM fact_content_lifecycle
WHERE assessment_date = '2026-12-15'
GROUP BY assessment_date, assessment_version, workspace_id, artifact_type
ORDER BY workspace_id, artifact_type;

-- 2. Exact and bounded inactivity distribution
SELECT assessment_date, inactivity_evidence_classification, inactivity_bucket, item_count
FROM vw_content_inactivity_distribution
WHERE assessment_date = '2026-12-15'
ORDER BY inactivity_evidence_classification, inactivity_bucket;

-- 3. Confirmed unused content
SELECT artifact_id, item_type, workspace_id, content_age_days, last_qualifying_consumption_at, reason_code
FROM vw_unused_content_investigation
WHERE assessment_date = '2026-12-15' AND usage_classification = 'eligible_unused'
ORDER BY item_type, artifact_id;

-- 4. Unknown consumption evidence
SELECT artifact_id, item_type, workspace_id, usage_classification, reason_code, evidence_status
FROM vw_unused_content_investigation
WHERE assessment_date = '2026-08-31' AND assessment_version = 'kinfield-assessment-1'
  AND usage_classification = 'insufficient_evidence'
ORDER BY artifact_id;

-- 5. Model consumption through multiple reports
SELECT target_artifact_id AS model_id, COUNT(DISTINCT activity_event_id) AS consumption_events
FROM fact_activity_attribution
WHERE assessment_date = '2026-12-15'
  AND attribution_kind IN ('event_level_model', 'indirect_model', 'direct_model')
  AND consumption_eligible
GROUP BY target_artifact_id
HAVING COUNT(DISTINCT activity_event_id) > 1
ORDER BY consumption_events DESC, model_id;

-- 6. Stale semantic models
SELECT model_id, workspace_id, last_successful_refresh_at, hours_beyond_threshold, freshness_classification
FROM fact_model_refresh_state
WHERE assessment_date = '2026-12-15' AND freshness_classification = 'confirmed_stale'
ORDER BY model_id;

-- 7. Reports affected by stale models
SELECT report_id, report_name, report_workspace_id, model_id, model_workspace_id, cross_workspace_binding
FROM vw_stale_models_and_reports
WHERE assessment_date = '2026-12-15' AND freshness_classification = 'confirmed_stale' AND has_associated_report
ORDER BY model_id, report_id;

-- 8. Stale models without reports
SELECT model_id, model_name, model_workspace_id, last_successful_refresh_at
FROM vw_stale_models_and_reports
WHERE assessment_date = '2026-12-15' AND freshness_classification = 'confirmed_stale' AND NOT has_associated_report
ORDER BY model_id;

-- 9. Confirmed orphaned content
SELECT artifact_id, item_type, workspace_id, ownership_classification, owner_count
FROM vw_orphaned_content
WHERE assessment_date = '2026-12-15' AND confirmed_orphaned
ORDER BY artifact_id;

-- 10. Approved non-person ownership
SELECT artifact_id, item_type, workspace_id, ownership_classification, owner_count
FROM vw_orphaned_content
WHERE assessment_date = '2026-12-15' AND approved_non_person_owner
ORDER BY artifact_id;

-- 11. Workspace direct individual access
SELECT workspace_id, COUNT(DISTINCT principal_id) AS direct_users
FROM vw_workspace_access
WHERE assessment_date = '2026-12-15'
  AND principal_type = 'User'
  AND workspace_role IN ('Member', 'Contributor', 'Viewer')
GROUP BY workspace_id
ORDER BY direct_users DESC, workspace_id;

-- 12. Personal workspace sharing
SELECT workspace_id, personal_workspace_shared, evidence_status
FROM fact_workspace_governance_classification
WHERE assessment_date = '2026-12-15' AND workspace_classification = 'personal'
ORDER BY workspace_id;

-- 13. Workspace compliance reasons
SELECT workspace_id, compliance_reasons, missing_enabled_admin, missing_required_tag
FROM fact_workspace_governance_classification
WHERE assessment_date = '2026-12-15' AND workspace_classification = 'shared'
ORDER BY workspace_id;

-- 14. Elevated access
SELECT workspace_id, elevated_access_violation, unknown_approval_status
FROM fact_workspace_governance_classification
WHERE assessment_date = '2026-07-31' AND workspace_classification = 'shared'
ORDER BY elevated_access_violation DESC, workspace_id;

-- 15. External administrator authorization
SELECT workspace_id, principal_id, authorization_classification, approval_status, evidence_status
FROM fact_approved_external_admin
WHERE assessment_date = '2026-07-31'
ORDER BY workspace_id, principal_id;

-- 16. Original versus restated assessment comparison
SELECT assessment_version, evidence_cutoff, measurement_period_start, measurement_period_end
FROM gold_assessment_context
WHERE assessment_date = '2026-08-31'
ORDER BY assessment_version;

-- 17. Candidate KPI results and evidence status
SELECT assessment_date, assessment_version, kpi_id, numerator, denominator, actual_value, evidence_status, candidate_disposition
FROM fact_assessment_kpi
ORDER BY assessment_date, assessment_version, kpi_id;

-- 18. August governance KPI dispositions after last-known versus assessment-confirmed selection.
-- Official eligibility requires the assessment-date access extract. Last-known 24 August facts remain diagnostic.
SELECT assessment_date, assessment_version, kpi_id, numerator, denominator, actual_value, evidence_status, official_eligible
FROM fact_assessment_kpi
WHERE assessment_date = '2026-08-31'
  AND kpi_id IN ('individual_access_policy_violation_rate', 'non_compliant_workspace_rate', 'elevated_access_sprawl')
ORDER BY assessment_version, kpi_id;

-- 19. Last-known versus assessment-confirmed access for the August workspace with a missing 31 August extract
SELECT assessment_version, assignment_type, last_known_state, assessment_confirmed_state, assessment_eligibility, observation_age_days, selection_reason
FROM fact_workspace_access_state
WHERE assessment_date = '2026-08-31' AND workspace_id = '7ba399b7-ccbf-5108-93eb-a564095418b9'
ORDER BY assessment_version, assignment_type, principal_id;
