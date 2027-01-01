"""Write the DE-07A.1 supplementary attribute mapping matrix from the independent audit."""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = json.loads((ROOT / "runtime" / "de07a1-audit" / "supplementary-audit.json").read_text(encoding="utf-8"))
OUT = ROOT / "docs" / "engineering" / "silver-supplementary-attribute-matrix.csv"

ENVELOPE = {
    "source_id": ("Redundant source metadata", None, None, "Transport envelope."),
    "classification": ("Redundant source metadata", None, None, "Transport envelope."),
    "contract": ("Redundant source metadata", None, None, "Transport envelope."),
    "records": ("Redundant source metadata", None, None, "Payload wrapper."),
    "document": ("Redundant source metadata", None, None, "Payload wrapper."),
}

MAP = {
    ("supplementary.ownership_registry", "item_id"): ("Preserved directly", "ownership_assignment", "artifact_id", "Owned artifact identity."),
    ("supplementary.ownership_registry", "item_type"): ("Preserved directly", "ownership_assignment", "item_type", "Owned artifact type."),
    ("supplementary.ownership_registry", "owner_principal_id"): ("Preserved directly", "ownership_assignment", "owner_principal_id", "Owner principal identity."),
    ("supplementary.ownership_registry", "owner_kind"): ("Preserved directly", "ownership_assignment", "owner_kind", "Owner kind. ownership_role remains a compatibility alias."),
    ("supplementary.ownership_registry", "owner_status"): ("Preserved directly", "ownership_assignment", "owner_status", "Authoritative owner status. Not inferred from directory enablement."),
    ("supplementary.ownership_registry", "effective_from"): ("Preserved directly", "ownership_assignment", "effective_from", "Ownership effective start."),
    ("supplementary.ownership_registry", "effective_to"): ("Preserved directly", "ownership_assignment", "effective_to", "Ownership effective end. Missing remains open-ended."),
    ("supplementary.content_lifecycle", "content_id"): ("Preserved directly", "content_lifecycle_observation", "artifact_id", "Lifecycle artifact identity."),
    ("supplementary.content_lifecycle", "content_type"): ("Preserved through normalization", "content_lifecycle_observation", "artifact_type", "Lifecycle artifact type."),
    ("supplementary.content_lifecycle", "created_at"): ("Preserved directly", "content_lifecycle_observation", "created_at", "Explicit creation timestamp."),
    ("supplementary.content_lifecycle", "deleted_at"): ("Preserved directly", "content_lifecycle_observation", "deleted_at", "Explicit deletion timestamp."),
    ("supplementary.content_lifecycle", "effective_from"): ("Preserved directly", "content_lifecycle_observation", "effective_from", "Lifecycle effective start."),
    ("supplementary.content_lifecycle", "lifecycle_status"): ("Preserved through normalization", "content_lifecycle_observation", "lifecycle_state", "Lifecycle status."),
    ("supplementary.content_lifecycle", "observed_at"): ("Preserved directly", "content_lifecycle_observation", "source_observed_at", "Source observation time supplied by the registry."),
    ("supplementary.content_lifecycle", "source_classification"): ("Preserved directly", "content_lifecycle_observation", "source_classification", "Source-authored lifecycle classification."),
    ("supplementary.content_lifecycle", "workspace_id"): ("Preserved directly", "content_lifecycle_observation", "workspace_id", "Workspace scope."),
    ("supplementary.freshness_requirements", "model_id"): ("Preserved directly", "freshness_requirement", "model_id", "Semantic model identity."),
    ("supplementary.freshness_requirements", "refresh_dependent"): ("Preserved directly", "freshness_requirement", "refresh_dependent", "Refresh dependency. Unknown remains null."),
    ("supplementary.freshness_requirements", "freshness_class"): ("Preserved directly", "freshness_requirement", "freshness_class", "Daily, weekly, or not applicable."),
    ("supplementary.freshness_requirements", "max_age_hours"): ("Preserved through normalization", "freshness_requirement", "required_freshness_hours", "Freshness threshold in hours."),
    ("supplementary.freshness_requirements", "duration_threshold_minutes"): ("Preserved directly", "freshness_requirement", "duration_threshold_minutes", "Long-running refresh duration threshold."),
    ("supplementary.governance_exceptions", "exception_id"): ("Preserved directly", "governance_exception", "exception_id", "Exception identity."),
    ("supplementary.governance_exceptions", "exception_type"): ("Preserved directly", "governance_exception", "exception_type", "Typed exception. Not a universal exemption."),
    ("supplementary.governance_exceptions", "policy_id"): ("Preserved directly", "governance_exception", "policy_id", "Applicable policy."),
    ("supplementary.governance_exceptions", "workspace_id"): ("Preserved directly", "governance_exception", "workspace_id", "Workspace scope."),
    ("supplementary.governance_exceptions", "approval_status"): ("Preserved directly", "governance_exception", "approval_status", "Approval status."),
    ("supplementary.governance_exceptions", "approval_reference"): ("Preserved directly", "governance_exception", "approval_reference", "Approval reference."),
    ("supplementary.governance_exceptions", "effective_from"): ("Preserved directly", "governance_exception", "effective_from", "Exception effective start."),
    ("supplementary.governance_exceptions", "effective_to"): ("Preserved directly", "governance_exception", "effective_to", "Exception effective end."),
    ("supplementary.governance_exceptions", "reason"): ("Preserved through normalization", "governance_exception", "exception_reason", "Source-reported reason."),
    ("supplementary.governance_exceptions", "observed_at"): ("Preserved directly", "governance_exception", "source_observed_at", "Source observation time."),
    ("supplementary.approved_external_admins", "principal_id"): ("Preserved directly", "approved_external_admin", "principal_id", "Approved principal."),
    ("supplementary.approved_external_admins", "workspace_id"): ("Preserved directly", "approved_external_admin", "workspace_id", "Workspace scope. Approval is not tenant-wide."),
    ("supplementary.approved_external_admins", "effective_from"): ("Preserved directly", "approved_external_admin", "effective_from", "Approval effective start."),
    ("supplementary.workload_requirements", "workspace_id"): ("Preserved directly", "workload_requirement", "workspace_id", "Workload workspace."),
    ("supplementary.workload_requirements", "license_requirement"): ("Preserved directly", "workload_requirement", "license_requirement", "Named-user or capacity-based requirement. required_sku remains a compatibility alias."),
    ("supplementary.workload_requirements", "capacity_placement"): ("Preserved directly", "workload_requirement", "capacity_placement", "Source-defined placement requirement."),
    ("supplementary.capacity_expenditure", "capacity_id"): ("Preserved directly", "capacity_expenditure", "capacity_id", "Capacity identity."),
    ("supplementary.capacity_expenditure", "period_start"): ("Preserved directly", "capacity_expenditure", "period_start", "Expenditure period start."),
    ("supplementary.capacity_expenditure", "period_end"): ("Preserved directly", "capacity_expenditure", "period_end", "Expenditure period end. Not inferred from period start."),
    ("supplementary.capacity_expenditure", "amount_demonstration_dollars"): ("Preserved through normalization", "capacity_expenditure", "amount", "Demonstration-dollar amount."),
    ("supplementary.license_expenditure", "period_start"): ("Preserved directly", "license_expenditure", "period_start", "Expenditure period start."),
    ("supplementary.license_expenditure", "period_end"): ("Preserved directly", "license_expenditure", "period_end", "Expenditure period end."),
    ("supplementary.license_expenditure", "amount_demonstration_dollars"): ("Preserved through normalization", "license_expenditure", "amount", "Demonstration-dollar amount."),
    ("supplementary.item_permissions", "item_id"): ("Preserved through relational decomposition", "artifact_permission_assignment", "artifact_key", "Permission artifact identity."),
    ("supplementary.item_permissions", "principal_id"): ("Preserved directly", "artifact_permission_assignment", "principal_id", "Permission principal."),
    ("supplementary.item_permissions", "permission"): ("Preserved directly", "artifact_permission_assignment", "permission", "Permission value."),
    ("supplementary.item_permissions", "workspace_id"): ("Preserved directly", "artifact_permission_assignment", "workspace_id", "Workspace scope."),
    ("supplementary.item_permissions", "effective_from"): ("Preserved directly", "artifact_permission_assignment", "effective_from", "Permission effective start."),
    ("supplementary.item_permissions", "effective_to"): ("Preserved directly", "artifact_permission_assignment", "effective_to", "Permission effective end."),
    ("supplementary.item_permissions", "observation_kind"): ("Preserved directly", "artifact_permission_assignment", "observation_kind", "Grant or observation kind."),
    ("supplementary.gateway_architecture", "model_id"): ("Preserved directly", "gateway_architecture_assignment", "model_id", "Model identity."),
    ("supplementary.gateway_architecture", "architecture_class"): ("Preserved directly", "gateway_architecture_assignment", "architecture_class", "Gateway architecture class."),
    ("supplementary.gateway_availability", "gateway_id"): ("Preserved directly", "gateway_availability_interval", "gateway_id", "Gateway identity."),
    ("supplementary.gateway_availability", "interval_start"): ("Preserved directly", "gateway_availability_interval", "interval_start", "Interval start."),
    ("supplementary.gateway_availability", "interval_end"): ("Preserved directly", "gateway_availability_interval", "interval_end", "Interval end."),
    ("supplementary.gateway_availability", "state"): ("Preserved through normalization", "gateway_availability_interval", "availability_state", "Availability state."),
    ("supplementary.capacity_performance", "capacity_id"): ("Preserved directly", "capacity_utilization_observation", "capacity_id", "Capacity identity."),
    ("supplementary.capacity_performance", "hour_start"): ("Preserved directly", "capacity_utilization_observation", "hour_start", "Telemetry hour."),
    ("supplementary.capacity_performance", "utilization_pct"): ("Preserved directly", "capacity_utilization_observation", "utilization_pct", "Utilization percentage."),
    ("supplementary.capacity_performance", "telemetry_observed"): ("Preserved directly", "capacity_utilization_observation", "telemetry_observed", "Missing telemetry remains distinct from zero."),
    ("supplementary.capacity_performance", "interactive_operations"): ("Preserved directly", "capacity_utilization_observation", "interactive_operations", "Interactive operations."),
    ("supplementary.capacity_performance", "background_operations"): ("Preserved directly", "capacity_utilization_observation", "background_operations", "Background operations."),
    ("supplementary.capacity_performance", "delayed_operations"): ("Preserved directly", "capacity_utilization_observation", "delayed_operations", "Delayed operations."),
    ("supplementary.capacity_performance", "rejected_operations"): ("Preserved directly", "capacity_utilization_observation", "rejected_operations", "Rejected operations."),
    ("supplementary.capacity_performance", "eligible_operations"): ("Preserved directly", "capacity_utilization_observation", "eligible_operations", "Eligible operations."),
    ("supplementary.capacity_performance", "normal_operations"): ("Preserved directly", "capacity_utilization_observation", "normal_operations", "Normal operations."),
    ("supplementary.capacity_performance", "observed_minutes"): ("Preserved directly", "capacity_utilization_observation", "observed_minutes", "Observed minutes."),
    ("supplementary.capacity_performance", "provisioned_minutes"): ("Preserved directly", "capacity_utilization_observation", "provisioned_minutes", "Provisioned minutes."),
    ("supplementary.incidents", "incident_id"): ("Preserved directly", "incident", "incident_id", "Incident identity."),
    ("supplementary.incidents", "severity"): ("Preserved directly", "incident_observation", "severity", "Incident severity."),
    ("supplementary.incidents", "status"): ("Preserved through normalization", "incident_observation", "native_status", "Incident status."),
    ("supplementary.incidents", "category"): ("Preserved directly", "incident", "category", "Incident category."),
    ("supplementary.incidents", "opened_time"): ("Preserved through normalization", "incident", "opened_at", "Opened time."),
    ("supplementary.incidents", "resolved_time"): ("Preserved through normalization", "incident_observation", "resolved_at", "Resolved time."),
    ("supplementary.incidents", "duplicate_of"): ("Preserved directly", "incident", "duplicate_of", "Duplicate incident reference."),
    ("supplementary.adoption_targets", "version"): ("Preserved through normalization", "adoption_target", "source_authority", "Adoption target contract version retained as source authority context."),
    ("supplementary.adoption_targets", "full_month_active_users"): ("Preserved through relational decomposition", "adoption_target", "target_value", "Full-month active-user target."),
    ("supplementary.adoption_targets", "months"): ("Preserved through relational decomposition", "adoption_target", "target_scope", "Monthly target collection."),
    ("supplementary.adoption_targets", "months[].period_start"): ("Preserved directly", "adoption_target", "period_start", "Target period start."),
    ("supplementary.adoption_targets", "months[].period_end"): ("Preserved directly", "adoption_target", "period_end", "Target period end."),
    ("supplementary.adoption_targets", "months[].full_month_active_users"): ("Preserved directly", "adoption_target", "target_value", "Monthly active-user target."),
    ("supplementary.governance_policy", "version"): ("Preserved through normalization", "governance_policy", "policy_version", "Policy version."),
    ("supplementary.governance_policy", "max_direct_users"): ("Preserved through relational decomposition", "governance_policy", "policy_document", "Policy threshold retained in the policy document."),
    ("supplementary.governance_policy", "required_workspace_tag"): ("Preserved through relational decomposition", "governance_policy", "policy_document", "Required workspace tag retained in the policy document."),
    ("supplementary.governance_policy", "unused_observation_days"): ("Preserved through relational decomposition", "governance_policy", "policy_document", "Unused observation window retained in the policy document."),
    ("supplementary.governance_policy", "gateway_outage_hours"): ("Preserved through relational decomposition", "governance_policy", "policy_document", "Gateway outage threshold retained in the policy document."),
    ("supplementary.governance_policy", "rejected_operations_month"): ("Preserved through relational decomposition", "governance_policy", "policy_document", "Rejected-operation threshold retained in the policy document."),
    ("supplementary.governance_policy", "full_month_days_december"): ("Preserved through relational decomposition", "governance_policy", "policy_document", "December full-month day count retained in the policy document."),
    ("supplementary.governance_policy", "observed_days_december"): ("Preserved through relational decomposition", "governance_policy", "policy_document", "December observed-day count retained in the policy document."),
}

UNAVAILABLE_SOURCES = {
    "supplementary.employment_status": "No historical employment observations were supplied.",
    "supplementary.gateway_inventory": "No historical gateway inventory observations were supplied.",
}

UNAVAILABLE_FIELDS = {
    ("supplementary.ownership_registry", "approval_status"): "Historical ownership registry did not supply approval status.",
    ("supplementary.ownership_registry", "ownership_role"): "Historical ownership registry supplied owner_kind rather than a separate role.",
    ("supplementary.freshness_requirements", "effective_from"): "Historical freshness requirements did not supply effective start.",
    ("supplementary.freshness_requirements", "effective_to"): "Historical freshness requirements did not supply effective end.",
    ("supplementary.freshness_requirements", "exception_reference"): "Historical freshness requirements did not supply exception references.",
    ("supplementary.approved_external_admins", "approval_status"): "Historical approved-admin evidence did not supply approval status.",
    ("supplementary.approved_external_admins", "role_scope"): "Historical approved-admin evidence did not supply role scope.",
    ("supplementary.approved_external_admins", "effective_to"): "Historical approved-admin evidence did not supply effective end.",
    ("supplementary.workload_requirements", "effective_from"): "Historical workload requirements did not supply effective start.",
    ("supplementary.workload_requirements", "effective_to"): "Historical workload requirements did not supply effective end.",
    ("supplementary.workload_requirements", "required_sku"): "Historical workload requirements supplied license_requirement rather than a separate required SKU.",
    ("supplementary.capacity_expenditure", "currency"): "Historical capacity expenditure used demonstration dollars rather than a currency code.",
    ("supplementary.license_expenditure", "currency"): "Historical license expenditure used demonstration dollars rather than a currency code.",
    ("supplementary.license_expenditure", "sku_part_number"): "Historical license expenditure did not supply SKU part number.",
    ("supplementary.content_lifecycle", "effective_to"): "Historical lifecycle evidence did not supply effective end.",
}


def main() -> int:
    rows = []
    restored = {
        "owner_status",
        "owner_kind",
        "item_type",
        "effective_from",
        "effective_to",
        "created_at",
        "deleted_at",
        "refresh_dependent",
        "duration_threshold_minutes",
        "freshness_class",
        "exception_type",
        "approval_status",
        "workspace_id",
        "capacity_placement",
        "period_end",
        "license_requirement",
    }
    for source_id, source in AUDIT["sources"].items():
        if source_id in UNAVAILABLE_SOURCES:
            rows.append({
                "source_identifier": source_id,
                "source_field_path": "(no observations)",
                "native_data_type": "",
                "business_meaning": UNAVAILABLE_SOURCES[source_id],
                "source_grain": "source observation",
                "source_authority": source_id,
                "historical_semantics": "No historical records.",
                "actual_evidence_availability": "unavailable",
                "legacy_silver_representation": "absent",
                "silver_v2_representation": "empty table or completeness only",
                "standardized_data_type": "",
                "transformation_rule": "Do not fabricate observations.",
                "null_semantics": "missing evidence",
                "completeness_implications": "complete empty or unavailable",
                "sensitivity_classification": "operational",
                "downstream_dependencies": "orphaned content or gateway inventory",
                "validation_status": "independently verified absence",
                "disposition": "Unsupported or unavailable",
            })
            continue
        for path, meta in (source.get("fields") or {}).items():
            mapped = MAP.get((source_id, path))
            disposition, table, column, meaning = mapped if mapped else ("Requires owner decision", None, None, "Unmapped source field.")
            types = ",".join(sorted((meta.get("types") or {}).keys()))
            rows.append({
                "source_identifier": source_id,
                "source_field_path": path,
                "native_data_type": types,
                "business_meaning": meaning,
                "source_grain": "source record",
                "source_authority": source_id,
                "historical_semantics": "Authoritative supplementary historical evidence.",
                "actual_evidence_availability": f"present={meta.get('present')} non_null={meta.get('non_null')}",
                "legacy_silver_representation": "legacy supplementary table where previously implemented",
                "silver_v2_representation": f"{table}.{column}" if table else "",
                "standardized_data_type": "see column contract",
                "transformation_rule": disposition,
                "null_semantics": "null remains unknown or not supplied",
                "completeness_implications": "parent completeness does not imply child completeness",
                "sensitivity_classification": "operational",
                "downstream_dependencies": "Gold analytical contracts",
                "validation_status": "independently validated" if mapped else "unmapped",
                "disposition": disposition,
            })
        for key in source.get("payload_keys") or {}:
            disposition, table, column, meaning = ENVELOPE.get(key, ("Redundant source metadata", None, None, "Payload envelope."))
            rows.append({
                "source_identifier": source_id,
                "source_field_path": f"payload.{key}",
                "native_data_type": "string_or_object",
                "business_meaning": meaning,
                "source_grain": "payload",
                "source_authority": source_id,
                "historical_semantics": "Transport metadata.",
                "actual_evidence_availability": "present",
                "legacy_silver_representation": "not a business column",
                "silver_v2_representation": "provenance and lineage",
                "standardized_data_type": "",
                "transformation_rule": disposition,
                "null_semantics": "not applicable",
                "completeness_implications": "none",
                "sensitivity_classification": "operational",
                "downstream_dependencies": "none",
                "validation_status": "documented",
                "disposition": disposition,
            })
    for (source_id, field), meaning in UNAVAILABLE_FIELDS.items():
        rows.append({
            "source_identifier": source_id,
            "source_field_path": field,
            "native_data_type": "",
            "business_meaning": meaning,
            "source_grain": "source record",
            "source_authority": source_id,
            "historical_semantics": "Attribute requested by the analytical contract but not supplied historically.",
            "actual_evidence_availability": "not supplied",
            "legacy_silver_representation": "absent or unused",
            "silver_v2_representation": "column exists and remains null when unsupplied",
            "standardized_data_type": "see column contract",
            "transformation_rule": "Do not fabricate unavailable source attributes.",
            "null_semantics": "null means not supplied",
            "completeness_implications": "unavailable is not a transformation defect",
            "sensitivity_classification": "operational",
            "downstream_dependencies": "Gold must treat as unknown where required",
            "validation_status": "independently verified absence",
            "disposition": "Unsupported or unavailable",
        })
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    counts = {}
    for row in rows:
        counts[row["disposition"]] = counts.get(row["disposition"], 0) + 1
    summary = {
        "rows": len(rows),
        "dispositions": counts,
        "unmapped": [row["source_identifier"] + "." + row["source_field_path"] for row in rows if row["disposition"] == "Requires owner decision"],
        "restored_field_names": sorted(restored),
    }
    (ROOT / "docs" / "engineering" / "de07a1-evidence" / "attribute-matrix-summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0 if not summary["unmapped"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
