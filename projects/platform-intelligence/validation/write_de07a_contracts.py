"""Write proposed DE-07A machine-readable Gold contracts. Non-production."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "config" / "contracts" / "gold"
STATUS = "proposed_de07a"


def col(name, logical, meaning, nullable=True, key=False, unit=None):
    return {
        "name": name,
        "logical_type": logical,
        "meaning": meaning,
        "nullable": nullable,
        "key_participation": key,
        "unit": unit,
        "missing_value_behavior": "required" if not nullable else "null_with_evidence_status",
    }


TABLES = [
    ("gold_assessment_context", "shared", "One assessment identity", "assessment_key", "DE-07B", "published"),
    ("gold_date", "shared", "One calendar date", "date_key", "DE-07B", "published"),
    ("gold_transformation_run", "shared", "One Gold execution", "gold_run_id", "DE-07B", "published"),
    ("gold_business_rule_version", "shared", "One versioned business-rule set", "rule_version_id", "DE-07B", "published"),
    ("dim_workspace_as_of", "shared", "Workspace identity as of an assessment", "workspace_as_of_id", "DE-07B", "published"),
    ("dim_content_as_of", "shared", "Report identity as of an assessment", "content_as_of_id", "DE-07B", "published"),
    ("dim_semantic_model_as_of", "shared", "Model identity as of an assessment", "model_as_of_id", "DE-07B", "published"),
    ("dim_principal_as_of", "shared", "Principal identity as of an assessment", "principal_as_of_id", "DE-07B", "published"),
    ("dim_capacity_as_of", "shared", "Capacity identity as of an assessment", "capacity_as_of_id", "DE-07B", "published"),
    ("dim_gateway_as_of", "shared", "Gateway identity as of an assessment", "gateway_as_of_id", "DE-07B", "published"),
    ("fact_content_lifecycle", "inventory", "Content lifecycle as of an assessment", "lifecycle_fact_id", "DE-07B", "published"),
    ("fact_content_inactivity", "inventory", "Content inactivity intelligence as of an assessment", "inactivity_fact_id", "DE-07B", "published"),
    ("fact_activity_attribution", "inventory", "Assessment-eligible activity attribution", "attribution_fact_id", "DE-07B", "published"),
    ("fact_ownership_state", "inventory", "Ownership state as of an assessment", "ownership_fact_id", "DE-07B", "published"),
    ("fact_workspace_access_state", "governance", "Workspace access as of an assessment", "access_fact_id", "DE-07B", "published"),
    ("fact_item_permission_state", "governance", "Item permission as of an assessment", "permission_fact_id", "DE-07B", "published"),
    ("fact_governance_exception", "governance", "Effective-dated governance exception", "exception_fact_id", "DE-07B", "published"),
    ("fact_approved_external_admin", "governance", "Workspace-scoped approved external admin", "admin_fact_id", "DE-07B", "published"),
    ("fact_workspace_governance_classification", "governance", "Versioned workspace governance classification", "governance_class_id", "DE-07B", "published"),
    ("fact_freshness_requirement", "model_health", "Model freshness requirement", "freshness_req_id", "DE-07C", "published"),
    ("fact_model_refresh_state", "model_health", "Model refresh state as of an assessment", "refresh_state_id", "DE-07C", "published"),
    ("fact_refresh_event", "model_health", "Refresh event eligible for an assessment", "refresh_fact_id", "DE-07C", "published"),
    ("fact_report_model_binding", "model_health", "Historical report-model binding as of an assessment", "binding_fact_id", "DE-07C", "published"),
    ("fact_model_reuse_state", "model_health", "Model reuse state as of an assessment", "reuse_fact_id", "DE-07C", "published"),
    ("fact_gateway_architecture", "model_health", "Gateway architecture assignment", "architecture_fact_id", "DE-07C", "published"),
    ("fact_gateway_availability_interval", "reliability", "Gateway availability interval", "gateway_interval_fact_id", "DE-07C", "published"),
    ("fact_incident", "reliability", "Incident eligible for an assessment", "incident_fact_id", "DE-07C", "published"),
    ("fact_capacity_utilization_hour", "reliability", "Capacity hour measurement", "capacity_hour_fact_id", "DE-07C", "published"),
    ("fact_adoption_period", "adoption", "Adoption measurement for an assessment period", "adoption_fact_id", "DE-07D", "published"),
    ("fact_endorsed_consumption", "adoption", "Endorsed report consumption event", "endorsed_fact_id", "DE-07D", "published"),
    ("fact_workspace_attention", "adoption", "Workspace view concentration inputs", "attention_fact_id", "DE-07D", "published"),
    ("fact_license_assignment", "licensing", "Distinct principal-SKU assignment as of an assessment", "license_fact_id", "DE-07D", "published"),
    ("fact_user_entitlement", "licensing", "Versioned user entitlement classification", "entitlement_fact_id", "DE-07D", "published"),
    ("fact_workspace_workload_requirement", "licensing", "Workspace workload requirement", "workload_fact_id", "DE-07D", "published"),
    ("fact_workspace_placement", "licensing", "Workspace capacity placement as of an assessment", "placement_fact_id", "DE-07D", "published"),
    ("fact_expenditure", "finops", "Expenditure period allocation", "expenditure_fact_id", "DE-07D", "published"),
    ("fact_capacity_efficiency", "finops", "Capacity efficiency inputs for an assessment period", "efficiency_fact_id", "DE-07D", "published"),
    ("fact_evidence_sufficiency", "evidence", "Evidence sufficiency for an analytical result", "sufficiency_id", "DE-07E", "published"),
    ("fact_assessment_kpi", "assessment", "KPI actual for an assessment identity", "assessment_kpi_id", "DE-07E", "published"),
    ("fact_kpi_contribution", "assessment", "KPI contributing entity", "contribution_id", "DE-07E", "published"),
    ("fact_assessment_evidence_coverage", "assessment", "KPI evidence coverage for an assessment", "coverage_id", "DE-07E", "published"),
]

VIEWS = [
    ("vw_content_inactivity_distribution", "inventory", "DE-07B"),
    ("vw_unused_content_investigation", "inventory", "DE-07B"),
    ("vw_stale_models_and_reports", "model_health", "DE-07C"),
    ("vw_orphaned_content", "inventory", "DE-07B"),
    ("vw_workspace_access", "governance", "DE-07B"),
    ("vw_governance_exceptions", "governance", "DE-07B"),
    ("vw_model_reuse", "model_health", "DE-07C"),
    ("vw_refresh_trends", "model_health", "DE-07C"),
    ("vw_gateway_availability", "reliability", "DE-07C"),
    ("vw_incident_history", "reliability", "DE-07C"),
    ("vw_capacity_utilization", "reliability", "DE-07C"),
    ("vw_adoption_trends", "adoption", "DE-07D"),
    ("vw_licensing_placement", "licensing", "DE-07D"),
    ("vw_commercial_efficiency", "finops", "DE-07D"),
    ("vw_evidence_completeness", "evidence", "DE-07E"),
]

COMMON_COLS = [
    col("assessment_key", "string", "Assessment date and version identity.", False, True),
    col("assessment_date", "date", "Business as-of date.", False),
    col("assessment_version", "string", "Original or restated assessment version.", False),
    col("evidence_cutoff", "timestamp", "Evidence availability cutoff.", False),
    col("evidence_baseline", "string", "Authoritative evidence generation version.", False),
    col("rule_version_id", "string", "Business rule version.", False),
    col("analytical_contract_version", "string", "Gold analytical contract version.", False),
    col("gold_run_id", "string", "Transformation execution identity.", False),
    col("evidence_status", "string", "Available, incomplete, insufficient, unavailable, not applicable, observed zero, or undefined.", False),
]


def table_columns(name, pk):
    cols = [col(pk, "string", "Primary key.", False, True)]
    if name != "gold_date" and name != "gold_transformation_run" and name != "gold_business_rule_version":
        cols.extend(COMMON_COLS)
    extras = {
        "gold_assessment_context": [
            col("observation_start", "date", "Measurement period start.", False),
            col("observation_end", "date", "Measurement period end.", False),
            col("is_restated", "boolean", "Whether this identity is a restatement.", False),
            col("supersedes", "string", "Prior assessment version superseded by a restatement."),
            col("is_partial_month", "boolean", "Partial-month assessment flag.", False),
        ],
        "fact_content_inactivity": [
            col("artifact_id", "string", "Report or model identifier.", False),
            col("item_type", "string", "report or semantic_model.", False),
            col("created_at", "timestamp", "Lifecycle creation timestamp."),
            col("age_days", "int", "Age in days at assessment date.", unit="days"),
            col("last_qualifying_consumption_at", "timestamp", "Last qualifying consumption on or before assessment."),
            col("inactivity_days", "int", "Days since last qualifying consumption.", unit="days"),
            col("unused_90d_flag", "boolean", "Approved 90-day unused classification. Distinct from reusable inactivity."),
            col("attribution_completeness", "string", "Whether model attribution is complete for this item."),
        ],
        "fact_ownership_state": [
            col("artifact_id", "string", "Owned artifact.", False),
            col("owner_principal_id", "string", "Owner principal."),
            col("owner_kind", "string", "user, service, group, or none."),
            col("owner_status", "string", "active, departed, disabled, or absent."),
            col("effective_from", "date", "Ownership effective start."),
            col("effective_to", "date", "Ownership effective end."),
        ],
        "fact_assessment_kpi": [
            col("kpi_id", "string", "Approved KPI identifier.", False),
            col("actual_value", "decimal", "KPI actual. Null when undefined or insufficient."),
            col("numerator", "decimal", "Independent numerator evidence."),
            col("denominator", "decimal", "Independent denominator evidence."),
            col("unit", "string", "KPI unit.", False),
        ],
        "fact_capacity_utilization_hour": [
            col("capacity_id", "string", "Capacity identifier.", False),
            col("interval_start_at", "timestamp", "Hour start.", False),
            col("telemetry_observed", "boolean", "Whether telemetry was observed.", False),
            col("utilization_pct", "decimal", "Observed utilization percentage.", unit="percent"),
            col("delayed_operations", "int", "Delayed operations.", unit="operations"),
            col("rejected_operations", "int", "Rejected operations.", unit="operations"),
            col("consumed_capacity_unit_seconds", "decimal", "CU-seconds when supplied by source.", unit="cu_seconds"),
        ],
        "fact_user_entitlement": [
            col("principal_id", "string", "User principal.", False),
            col("sku_part_number", "string", "Assigned SKU part number."),
            col("entitlement_class", "string", "entitled, not_entitled, unknown, or not_applicable.", False),
            col("assignment_origin_count", "int", "Distinct assignment origins. Does not inflate licensed-user counts."),
        ],
        "fact_workspace_placement": [
            col("workspace_id", "string", "Workspace identifier.", False),
            col("capacity_id", "string", "Historical capacity assignment."),
            col("placement_class", "string", "shared, dedicated_active, dedicated_inactive, or unknown.", False),
        ],
    }
    cols.extend(extras.get(name, []))
    return cols


RELATIONSHIPS = [
    {"from_table": "dim_workspace_as_of", "from_column": "assessment_key", "to_table": "gold_assessment_context", "to_column": "assessment_key"},
    {"from_table": "fact_content_inactivity", "from_column": "assessment_key", "to_table": "gold_assessment_context", "to_column": "assessment_key"},
    {"from_table": "fact_ownership_state", "from_column": "assessment_key", "to_table": "gold_assessment_context", "to_column": "assessment_key"},
    {"from_table": "fact_assessment_kpi", "from_column": "assessment_key", "to_table": "gold_assessment_context", "to_column": "assessment_key"},
    {"from_table": "fact_kpi_contribution", "from_column": "assessment_key", "to_table": "gold_assessment_context", "to_column": "assessment_key"},
    {"from_table": "fact_evidence_sufficiency", "from_column": "assessment_key", "to_table": "gold_assessment_context", "to_column": "assessment_key"},
    {"from_table": "fact_content_inactivity", "from_column": "artifact_id", "to_table": "dim_content_as_of", "to_column": "artifact_id"},
    {"from_table": "fact_model_refresh_state", "from_column": "model_id", "to_table": "dim_semantic_model_as_of", "to_column": "model_id"},
    {"from_table": "fact_workspace_placement", "from_column": "workspace_id", "to_table": "dim_workspace_as_of", "to_column": "workspace_id"},
    {"from_table": "fact_user_entitlement", "from_column": "principal_id", "to_table": "dim_principal_as_of", "to_column": "principal_id"},
]


def kpi(kpi_id, subject, unit, numerator, denominator, gold_tables, notes):
    return {
        "kpi_id": kpi_id,
        "contract_status": STATUS,
        "subject": subject,
        "unit": unit,
        "definition_preserved": True,
        "numerator": numerator,
        "denominator": denominator,
        "required_gold_tables": gold_tables,
        "implementation_phase": "DE-07E",
        "notes": notes,
    }


METRICS = [
    kpi("unused_content_rate", "inventory_content_hygiene", "ratio", "Unused eligible items aged at least 90 days", "Eligible items aged at least 90 days", ["fact_content_lifecycle", "fact_content_inactivity", "fact_activity_attribution"], "Reusable inactivity is broader than the 90-day KPI."),
    kpi("stale_content_rate", "inventory_content_hygiene", "ratio", "Refresh-dependent models older than freshness allowance", "Refresh-dependent models with complete refresh history", ["fact_freshness_requirement", "fact_model_refresh_state"], "Requires restored refresh_dependent."),
    kpi("orphaned_content_rate", "inventory_content_hygiene", "ratio", "Items with departed, disabled, or absent owners", "Items with resolved ownership", ["fact_ownership_state"], "Requires restored owner_status. Do not use account_enabled."),
    kpi("individual_access_policy_violation_rate", "governance_security", "ratio", "Shared workspaces over max_direct_users", "Eligible shared workspaces", ["fact_workspace_access_state", "fact_governance_exception"], "Requires restored typed exceptions."),
    kpi("personal_workspace_sharing_rate", "governance_security", "ratio", "Personal workspaces with non-owner sharing", "Personal workspaces", ["fact_workspace_access_state", "fact_item_permission_state"], ""),
    kpi("non_compliant_workspace_rate", "governance_security", "ratio", "Shared workspaces missing enabled admin or required tag", "Eligible shared workspaces", ["fact_workspace_governance_classification"], ""),
    kpi("elevated_access_sprawl", "governance_security", "ratio", "Shared workspaces with unapproved guest admin or excess member admins", "Eligible shared workspaces", ["fact_workspace_access_state", "fact_approved_external_admin"], "Requires restored workspace_id on approved admins."),
    kpi("refresh_failure_rate", "semantic_model_data_health", "ratio", "Failed terminal refreshes", "Completed and failed refreshes", ["fact_refresh_event"], ""),
    kpi("long_running_refresh_rate", "semantic_model_data_health", "ratio", "Completed refreshes over duration threshold", "Completed refreshes with timestamps", ["fact_refresh_event", "fact_freshness_requirement"], "Requires restored duration_threshold_minutes."),
    kpi("model_reuse_rate", "semantic_model_data_health", "ratio", "Models bound to at least two reports", "Models with at least one binding", ["fact_report_model_binding", "fact_model_reuse_state"], ""),
    kpi("gateway_dependency_rate", "semantic_model_data_health", "ratio", "Cloud-preferred models with a gateway id", "Cloud-preferred models", ["fact_gateway_architecture"], ""),
    kpi("incident_frequency", "reliability_operations", "count", "Non-duplicate severity 1 or 2 incidents in configured categories", None, ["fact_incident"], "December uses the raw count."),
    kpi("gateway_availability", "reliability_operations", "ratio", "Available minutes", "Observed minutes after maintenance", ["fact_gateway_availability_interval"], ""),
    kpi("capacity_throttling_rate", "reliability_operations", "ratio", "Delayed plus rejected operations", "Eligible operations", ["fact_capacity_utilization_hour"], "Percentage and operation counts. CU-seconds not required."),
    kpi("active_monthly_users", "usage_adoption", "users", "Distinct users with a report view in the month", None, ["fact_adoption_period"], ""),
    kpi("endorsed_content_consumption", "usage_adoption", "ratio", "Views of Certified or Promoted reports", "Report views", ["fact_endorsed_consumption"], ""),
    kpi("consumption_to_creation_ratio", "usage_adoption", "views_per_create", "Views", "Creates", ["fact_adoption_period"], "Zero creates with positive views is undefined."),
    kpi("concentration_of_attention", "usage_adoption", "ratio", "Views in the top workspace set including cutoff ties", "Eligible workspace views", ["fact_workspace_attention"], ""),
    kpi("cost_per_active_user", "finops_capacity", "demonstration_dollars_per_user", "Demonstration expenditure", "Active monthly users", ["fact_expenditure", "fact_adoption_period"], "Requires restored period_end."),
    kpi("unused_capacity_cost", "finops_capacity", "ratio", "Estimated unused cost after 30 percent headroom", "Capacity expenditure", ["fact_capacity_efficiency", "fact_expenditure"], "Estimate is not recoverable savings."),
    kpi("capacity_utilization_efficiency", "finops_capacity", "ratio", "Healthy provisioned minutes", "Observed provisioned minutes", ["fact_capacity_efficiency"], "Healthy is 40 through 80 inclusive."),
    kpi("workload_to_license_alignment", "finops_capacity", "ratio", "Workspaces meeting license and placement requirements", "Eligible classified workspaces", ["fact_user_entitlement", "fact_workspace_placement", "fact_workspace_workload_requirement"], "Official definition unchanged pending D-07-LIC-01."),
]


DEPENDENCIES = [
    {"legacy_gold": "gold.kpis.unused_content", "silver_v2": ["content_lifecycle_observation", "activity_event", "activity_attribution", "activity_coverage_period"], "proposed_gold": ["fact_content_lifecycle", "fact_content_inactivity", "fact_activity_attribution"], "silver_correction_required": True},
    {"legacy_gold": "gold.kpis.stale_content", "silver_v2": ["freshness_requirement", "refresh_event"], "proposed_gold": ["fact_freshness_requirement", "fact_model_refresh_state"], "silver_correction_required": True},
    {"legacy_gold": "gold.kpis.orphaned_content", "silver_v2": ["ownership_assignment"], "proposed_gold": ["fact_ownership_state"], "silver_correction_required": True},
    {"legacy_gold": "gold.kpis.individual_access", "silver_v2": ["workspace_role_assignment", "governance_exception"], "proposed_gold": ["fact_workspace_access_state", "fact_governance_exception"], "silver_correction_required": True},
    {"legacy_gold": "gold.kpis.personal_sharing", "silver_v2": ["workspace_role_assignment", "artifact_permission_assignment"], "proposed_gold": ["fact_workspace_access_state", "fact_item_permission_state"], "silver_correction_required": False},
    {"legacy_gold": "gold.kpis.noncompliant_workspace", "silver_v2": ["workspace_role_assignment", "workspace_observation", "governance_exception"], "proposed_gold": ["fact_workspace_governance_classification"], "silver_correction_required": True},
    {"legacy_gold": "gold.kpis.elevated_access", "silver_v2": ["workspace_role_assignment", "approved_external_admin"], "proposed_gold": ["fact_workspace_access_state", "fact_approved_external_admin"], "silver_correction_required": True},
    {"legacy_gold": "gold.kpis.refresh_failure", "silver_v2": ["refresh_event", "completeness_record"], "proposed_gold": ["fact_refresh_event"], "silver_correction_required": False},
    {"legacy_gold": "gold.kpis.long_running", "silver_v2": ["refresh_event", "freshness_requirement"], "proposed_gold": ["fact_refresh_event", "fact_freshness_requirement"], "silver_correction_required": True},
    {"legacy_gold": "gold.kpis.model_reuse", "silver_v2": ["report_model_binding", "governance_exception"], "proposed_gold": ["fact_report_model_binding", "fact_model_reuse_state"], "silver_correction_required": True},
    {"legacy_gold": "gold.kpis.gateway_dependency", "silver_v2": ["gateway_architecture_assignment", "semantic_model_observation"], "proposed_gold": ["fact_gateway_architecture"], "silver_correction_required": False},
    {"legacy_gold": "gold.kpis.incident_frequency", "silver_v2": ["incident", "incident_observation"], "proposed_gold": ["fact_incident"], "silver_correction_required": False},
    {"legacy_gold": "gold.kpis.gateway_availability", "silver_v2": ["gateway_availability_interval"], "proposed_gold": ["fact_gateway_availability_interval"], "silver_correction_required": False},
    {"legacy_gold": "gold.kpis.capacity_throttling", "silver_v2": ["capacity_utilization_observation"], "proposed_gold": ["fact_capacity_utilization_hour"], "silver_correction_required": False},
    {"legacy_gold": "gold.kpis.active_users", "silver_v2": ["activity_event", "activity_coverage_period"], "proposed_gold": ["fact_adoption_period"], "silver_correction_required": False},
    {"legacy_gold": "gold.kpis.endorsed_consumption", "silver_v2": ["activity_event", "report_observation"], "proposed_gold": ["fact_endorsed_consumption"], "silver_correction_required": False},
    {"legacy_gold": "gold.kpis.consumption_ratio", "silver_v2": ["activity_event", "activity_classification"], "proposed_gold": ["fact_adoption_period"], "silver_correction_required": False},
    {"legacy_gold": "gold.kpis.concentration", "silver_v2": ["activity_event"], "proposed_gold": ["fact_workspace_attention"], "silver_correction_required": False},
    {"legacy_gold": "gold.kpis.cost_per_user", "silver_v2": ["license_expenditure", "capacity_expenditure", "activity_event"], "proposed_gold": ["fact_expenditure", "fact_adoption_period"], "silver_correction_required": True},
    {"legacy_gold": "gold.kpis.unused_capacity_cost", "silver_v2": ["capacity_utilization_observation", "capacity_expenditure"], "proposed_gold": ["fact_capacity_efficiency", "fact_expenditure"], "silver_correction_required": True},
    {"legacy_gold": "gold.kpis.utilization_efficiency", "silver_v2": ["capacity_utilization_observation"], "proposed_gold": ["fact_capacity_efficiency"], "silver_correction_required": False},
    {"legacy_gold": "gold.kpis.workload_alignment", "silver_v2": ["user_license_assignment", "workload_requirement", "workspace_capacity_assignment"], "proposed_gold": ["fact_user_entitlement", "fact_workspace_placement", "fact_workspace_workload_requirement"], "silver_correction_required": True},
    {"legacy_gold": "scoring.pipeline", "silver_v2": ["incident", "capacity_utilization_observation", "gateway_availability_interval", "workspace_role_assignment"], "proposed_gold": ["fact_assessment_kpi", "fact_kpi_contribution", "fact_incident", "fact_capacity_utilization_hour", "fact_gateway_availability_interval"], "silver_correction_required": True},
    {"legacy_gold": "powerbi.platform_intelligence", "silver_v2": [], "proposed_gold": ["gold_assessment_context", "fact_assessment_kpi", "fact_content_inactivity", "fact_ownership_state", "fact_model_refresh_state"], "silver_correction_required": False},
]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    catalog = {
        "contract_status": STATUS,
        "physical_table_count": len(TABLES),
        "consumption_view_count": len(VIEWS),
        "tables": [
            {
                "name": name,
                "domain": domain,
                "grain": grain,
                "primary_key": pk,
                "implementation_phase": phase,
                "publication_eligibility": publication,
                "contract_status": STATUS,
            }
            for name, domain, grain, pk, phase, publication in TABLES
        ],
        "views": [
            {"name": name, "domain": domain, "implementation_phase": phase, "contract_status": STATUS}
            for name, domain, phase in VIEWS
        ],
    }
    columns = {
        "contract_status": STATUS,
        "tables": {name: table_columns(name, pk) for name, _, _, pk, _, _ in TABLES},
    }
    relationships = {"contract_status": STATUS, "relationships": RELATIONSHIPS}
    metrics = {"contract_status": STATUS, "kpi_count": len(METRICS), "metrics": METRICS}
    dependencies = {"contract_status": STATUS, "mappings": DEPENDENCIES}
    (OUT / "table-catalog.json").write_text(json.dumps(catalog, indent=2) + "\n", encoding="utf-8")
    (OUT / "column-schemas.json").write_text(json.dumps(columns, indent=2) + "\n", encoding="utf-8")
    (OUT / "relationships.json").write_text(json.dumps(relationships, indent=2) + "\n", encoding="utf-8")
    (OUT / "metric-contracts.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    (OUT / "dependency-matrix.json").write_text(json.dumps(dependencies, indent=2) + "\n", encoding="utf-8")
    (OUT / "README.md").write_text(
        "# Proposed Gold contracts\n\n"
        "These contracts are proposed in DE-07A. They are not approved, implemented, or validated production Gold contracts.\n\n"
        "- `table-catalog.json`\n"
        "- `column-schemas.json`\n"
        "- `relationships.json`\n"
        "- `metric-contracts.json`\n"
        "- `dependency-matrix.json`\n",
        encoding="utf-8",
    )
    print(json.dumps({"tables": len(TABLES), "views": len(VIEWS), "metrics": len(METRICS), "status": STATUS}))


if __name__ == "__main__":
    main()
