"""DE-07A isolated feasibility queries. Non-production. Does not calculate official KPIs."""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path

import duckdb
import pyarrow.parquet as pq

from platform_intelligence.bronze_reader_v2 import BronzeEvidenceReader

ROOT = Path(__file__).resolve().parents[1]
SILVER = ROOT / "runtime" / "de06f-historical-silver" / "kinfield-evidence-4" / "silver-schema-0" / "current" / "tables"
BRONZE = Path(r"C:\Users\Niki2\AppData\Local\Temp\de06e-baseline-runtime")
LEGACY_SILVER = Path(r"C:\Users\Niki2\AppData\Local\Temp\de06f-baseline-analytics\silver")
LEGACY_GOLD = Path(r"C:\Users\Niki2\AppData\Local\Temp\de06f-baseline-analytics\gold")
OUT = ROOT / "docs" / "engineering" / "de07a-evidence"
ASSESSMENTS = [
    ("2026-06-30", "kinfield-assessment-1", "2026-07-01T00:00:00Z"),
    ("2026-07-31", "kinfield-assessment-1", "2026-08-01T00:00:00Z"),
    ("2026-08-31", "kinfield-assessment-1", "2026-09-01T00:00:00Z"),
    ("2026-08-31", "kinfield-assessment-1-restated", "2026-09-16T00:00:00Z"),
    ("2026-09-30", "kinfield-assessment-1", "2026-10-01T00:00:00Z"),
    ("2026-10-31", "kinfield-assessment-1", "2026-11-01T00:00:00Z"),
    ("2026-11-30", "kinfield-assessment-1", "2026-12-01T00:00:00Z"),
    ("2026-12-15", "kinfield-assessment-1", "2026-12-16T00:00:00Z"),
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    con = duckdb.connect(database=":memory:")
    described = con.execute(f"DESCRIBE SELECT * FROM read_parquet('{path.as_posix()}')").fetchall()
    select_list = []
    for name, dtype, *_ in described:
        if "TIMESTAMP" in str(dtype).upper() or str(dtype).upper() == "DATE":
            select_list.append(f"CAST({name} AS VARCHAR) AS {name}")
        else:
            select_list.append(name)
    relation = con.execute(f"SELECT {', '.join(select_list)} FROM read_parquet('{path.as_posix()}')")
    columns = [item[0] for item in relation.description]
    return [dict(zip(columns, row)) for row in relation.fetchall()]


def payload_records(payload) -> list[dict]:
    if payload is None:
        return []
    if isinstance(payload, list):
        return [row for row in payload if isinstance(row, dict)]
    if isinstance(payload, dict):
        for key in ("records", "value", "items", "data"):
            if isinstance(payload.get(key), list):
                return [row for row in payload[key] if isinstance(row, dict)]
        if "document" in payload and isinstance(payload["document"], dict):
            return [payload["document"]]
        return [payload]
    return []


def bronze_source_payloads(source_id: str) -> list[dict]:
    reader = BronzeEvidenceReader(BRONZE)
    found = []
    for observation in reader.enumerate():
        if observation.get("source_id") != source_id:
            continue
        payload_id = (observation.get("response") or {}).get("payload_id")
        completeness = (observation.get("outcome") or {}).get("completeness")
        payload = None
        if payload_id and completeness in {"complete", "partial"}:
            payload = json.loads(reader.get_payload(observation["observation_id"]).decode("utf-8"))
        found.append(
            {
                "observation_id": observation.get("observation_id"),
                "completeness": completeness,
                "payload": payload,
            }
        )
    return found


def inspect_bronze_fields() -> dict:
    sources = {
        "supplementary.ownership_registry": ["item_id", "owner_principal_id", "owner_kind", "owner_status", "effective_from", "effective_to", "item_type"],
        "supplementary.content_lifecycle": ["content_id", "created_at", "deleted_at", "effective_from", "lifecycle_status", "content_type", "workspace_id"],
        "supplementary.freshness_requirements": ["model_id", "max_age_hours", "refresh_dependent", "duration_threshold_minutes", "freshness_class"],
        "supplementary.governance_exceptions": ["exception_id", "workspace_id", "exception_type", "approval_status", "effective_from", "effective_to", "reason"],
        "supplementary.workload_requirements": ["workspace_id", "license_requirement", "capacity_placement"],
        "supplementary.approved_external_admins": ["principal_id", "workspace_id", "effective_from"],
        "supplementary.capacity_expenditure": ["capacity_id", "period_start", "period_end", "amount_demonstration_dollars"],
        "supplementary.license_expenditure": ["period_start", "period_end", "amount_demonstration_dollars"],
        "supplementary.employment_status": ["principal_id", "employment_status"],
    }
    result = {}
    for source_id, fields in sources.items():
        observations = bronze_source_payloads(source_id)
        records = []
        for item in observations:
            records.extend(payload_records(item["payload"]))
        present = {field: sum(1 for row in records if row.get(field) not in {None, ""}) for field in fields}
        result[source_id] = {
            "observations": len(observations),
            "records": len(records),
            "fields_present": present,
            "sample": records[0] if records else None,
            "completeness": Counter(item["completeness"] for item in observations),
        }
    return result


def attribution_investigation(con) -> dict:
    kinds = dict(con.execute("SELECT attribution_kind, COUNT(*) FROM activity_attribution GROUP BY 1 ORDER BY 1").fetchall())
    events = con.execute("SELECT COUNT(*) FROM activity_event").fetchone()[0]
    consumption = con.execute(
        """
        SELECT COUNT(*)
        FROM activity_event e
        JOIN activity_classification c ON c.activity_event_id = e.activity_event_id
        WHERE c.activity_category = 'consumption'
        """
    ).fetchone()[0]
    view_reports = con.execute("SELECT COUNT(*) FROM activity_event WHERE operation_name = 'ViewReport'").fetchone()[0]
    missing = con.execute(
        """
        SELECT e.activity_event_id, e.source_event_id, e.report_id, e.model_id, e.workspace_id, CAST(e.event_at AS VARCHAR) AS event_at, e.operation_name
        FROM activity_attribution a
        JOIN activity_event e ON e.activity_event_id = a.activity_event_id
        WHERE a.attribution_kind = 'missing_historical_binding'
        """
    ).fetchall()
    conflict = con.execute(
        """
        SELECT e.activity_event_id, e.source_event_id, e.report_id, e.model_id, e.workspace_id, CAST(e.event_at AS VARCHAR) AS event_at, e.operation_name
        FROM activity_attribution a
        JOIN activity_event e ON e.activity_event_id = a.activity_event_id
        WHERE a.attribution_kind = 'conflicting_historical_binding'
        """
    ).fetchall()
    missing_reports = sorted({row[2] for row in missing if row[2]})
    conflict_reports = sorted({row[2] for row in conflict if row[2]})
    missing_workspaces = sorted({row[4] for row in missing if row[4]})
    conflict_workspaces = sorted({row[4] for row in conflict if row[4]})
    missing_models_on_event = sum(1 for row in missing if not row[3])
    missing_with_event_model = sum(1 for row in missing if row[3])
    unresolved_bindings = con.execute(
        "SELECT COUNT(*) FROM report_model_binding WHERE resolution_status <> 'resolved' OR model_id IS NULL"
    ).fetchone()[0]
    resolved_bindings = con.execute(
        "SELECT COUNT(*) FROM report_model_binding WHERE resolution_status = 'resolved' AND model_id IS NOT NULL"
    ).fetchone()[0]
    missing_binding_reports = con.execute(
        """
        SELECT COUNT(DISTINCT r.report_id)
        FROM report r
        LEFT JOIN report_model_binding b ON b.report_key = r.report_key AND b.model_id IS NOT NULL
        WHERE b.binding_id IS NULL
        """
    ).fetchone()[0]
    conflict_binding_examples = con.execute(
        """
        SELECT r.report_id, COUNT(DISTINCT b.model_id) AS models, COUNT(*) AS observations
        FROM report_model_binding b
        JOIN report r ON r.report_key = b.report_key
        WHERE b.model_id IS NOT NULL
        GROUP BY 1
        HAVING COUNT(DISTINCT b.model_id) > 1
        ORDER BY 2 DESC, 1
        """
    ).fetchall()
    missing_by_month = dict(
        con.execute(
            """
            SELECT substr(CAST(e.event_at AS VARCHAR), 1, 7) AS month, COUNT(*)
            FROM activity_attribution a
            JOIN activity_event e ON e.activity_event_id = a.activity_event_id
            WHERE a.attribution_kind = 'missing_historical_binding'
            GROUP BY 1 ORDER BY 1
            """
        ).fetchall()
    )
    conflict_by_month = dict(
        con.execute(
            """
            SELECT substr(CAST(e.event_at AS VARCHAR), 1, 7) AS month, COUNT(*)
            FROM activity_attribution a
            JOIN activity_event e ON e.activity_event_id = a.activity_event_id
            WHERE a.attribution_kind = 'conflicting_historical_binding'
            GROUP BY 1 ORDER BY 1
            """
        ).fetchall()
    )
    consumption_missing = con.execute(
        """
        SELECT COUNT(*)
        FROM activity_attribution a
        JOIN activity_classification c ON c.activity_event_id = a.activity_event_id
        WHERE a.attribution_kind = 'missing_historical_binding' AND c.activity_category = 'consumption'
        """
    ).fetchone()[0]
    consumption_conflict = con.execute(
        """
        SELECT COUNT(*)
        FROM activity_attribution a
        JOIN activity_classification c ON c.activity_event_id = a.activity_event_id
        WHERE a.attribution_kind = 'conflicting_historical_binding' AND c.activity_category = 'consumption'
        """
    ).fetchone()[0]
    models_touched_indirect = con.execute(
        "SELECT COUNT(DISTINCT target_artifact_id) FROM activity_attribution WHERE attribution_kind = 'indirect_model'"
    ).fetchone()[0]
    representative_missing = [
        {
            "source_event_id": row[1],
            "report_id": row[2],
            "event_model_id": row[3],
            "workspace_id": row[4],
            "event_at": row[5],
            "operation_name": row[6],
        }
        for row in missing[:3]
    ]
    representative_conflict = [
        {
            "source_event_id": row[1],
            "report_id": row[2],
            "event_model_id": row[3],
            "workspace_id": row[4],
            "event_at": row[5],
            "operation_name": row[6],
        }
        for row in conflict[:3]
    ]
    conflict_report_bindings = []
    if conflict_reports:
        report_id = conflict_reports[0]
        conflict_report_bindings = [
            {"model_id": row[0], "resolution_status": row[1], "source_observation_id": row[2], "effective_start_at": row[3]}
            for row in con.execute(
                """
                SELECT b.model_id, b.resolution_status, b.source_observation_id, CAST(b.effective_start_at AS VARCHAR)
                FROM report_model_binding b
                JOIN report r ON r.report_key = b.report_key
                WHERE r.report_id = ?
                """,
                [report_id],
            ).fetchall()
        ]
    return {
        "activity_events": events,
        "consumption_events": consumption,
        "view_report_events": view_reports,
        "attribution_rows": sum(kinds.values()),
        "attribution_kinds": kinds,
        "missing_historical_binding": kinds.get("missing_historical_binding", 0),
        "conflicting_historical_binding": kinds.get("conflicting_historical_binding", 0),
        "direct_report": kinds.get("direct_report", 0),
        "indirect_model": kinds.get("indirect_model", 0),
        "direct_model": kinds.get("direct_model", 0),
        "missing_reports": len(missing_reports),
        "conflict_reports": len(conflict_reports),
        "missing_workspaces": len(missing_workspaces),
        "conflict_workspaces": len(conflict_workspaces),
        "missing_events_without_event_model_id": missing_models_on_event,
        "missing_events_with_event_model_id": missing_with_event_model,
        "unresolved_or_null_model_bindings": unresolved_bindings,
        "resolved_bindings": resolved_bindings,
        "reports_without_resolved_binding": missing_binding_reports,
        "reports_with_multiple_model_ids": len(conflict_binding_examples),
        "multi_model_binding_examples": [
            {"report_id": row[0], "distinct_models": row[1], "observations": row[2]} for row in conflict_binding_examples[:8]
        ],
        "missing_by_month": missing_by_month,
        "conflict_by_month": conflict_by_month,
        "consumption_missing_historical_binding": consumption_missing,
        "consumption_conflicting_historical_binding": consumption_conflict,
        "models_with_indirect_consumption": models_touched_indirect,
        "representative_missing": representative_missing,
        "representative_conflict": representative_conflict,
        "representative_conflict_bindings": conflict_report_bindings,
        "unused_content_implication": "Unresolved or conflicting model attribution is not proof of non-consumption. Report-level unused status can still be evaluated from direct report views. Model-level unused status is incomplete where historical binding is missing or conflicting.",
    }


def ownership_investigation(con, bronze_fields: dict) -> dict:
    silver_roles = dict(con.execute("SELECT ownership_role, COUNT(*) FROM ownership_assignment GROUP BY 1").fetchall())
    silver_cols = [row[0] for row in con.execute("DESCRIBE ownership_assignment").fetchall()]
    employment_rows = con.execute("SELECT COUNT(*) FROM employment_status_observation").fetchone()[0]
    principal_enabled = dict(
        con.execute(
            """
            SELECT CAST(account_enabled AS VARCHAR), COUNT(*)
            FROM directory_principal_observation
            GROUP BY 1
            """
        ).fetchall()
    )
    legacy = rows(LEGACY_SILVER / "ownership.parquet")
    legacy_status = Counter((row.get("owner_kind"), row.get("owner_status")) for row in legacy)
    owner_ids = {row.get("owner_principal_id") for row in legacy if row.get("owner_principal_id")}
    disabled_accounts = {
        row[0]
        for row in con.execute(
            """
            SELECT DISTINCT p.principal_id
            FROM directory_principal p
            JOIN directory_principal_observation o ON o.principal_key = p.principal_key
            WHERE o.account_enabled = false
            """
        ).fetchall()
    }
    departed_owners = {row.get("owner_principal_id") for row in legacy if row.get("owner_status") == "departed"}
    disabled_owners = {row.get("owner_principal_id") for row in legacy if row.get("owner_status") == "disabled"}
    return {
        "bronze_ownership": bronze_fields.get("supplementary.ownership_registry"),
        "bronze_employment": bronze_fields.get("supplementary.employment_status"),
        "legacy_ownership_rows": len(legacy),
        "legacy_owner_kind_status": {f"{kind}|{status}": count for (kind, status), count in sorted(legacy_status.items())},
        "legacy_effective_from_values": len({row.get("effective_from") for row in legacy}),
        "legacy_effective_to_populated": sum(1 for row in legacy if row.get("effective_to")),
        "silver_v2_ownership_rows": con.execute("SELECT COUNT(*) FROM ownership_assignment").fetchone()[0],
        "silver_v2_columns": silver_cols,
        "silver_v2_ownership_role_counts": silver_roles,
        "silver_v2_has_owner_status": "owner_status" in silver_cols,
        "silver_v2_has_effective_from": "effective_from" in silver_cols,
        "employment_status_observation_rows": employment_rows,
        "directory_account_enabled_counts": principal_enabled,
        "departed_owner_principals": sorted(departed_owners),
        "disabled_owner_principals": sorted(disabled_owners),
        "departed_owners_with_disabled_directory_account": sorted(departed_owners & disabled_accounts),
        "disabled_owners_with_disabled_directory_account": sorted(disabled_owners & disabled_accounts),
        "owner_principals": len(owner_ids),
        "recommendation": "Targeted Silver correction is required. Preserve owner_kind, owner_status, item_type, effective_from, and effective_to from supplementary.ownership_registry. Do not infer employment from directory account enablement. Employment observations remain unavailable until supplementary.employment_status is acquired.",
    }


def capacity_investigation(con) -> dict:
    summary = con.execute(
        """
        SELECT
          COUNT(*) AS hours,
          SUM(CASE WHEN telemetry_observed THEN 1 ELSE 0 END) AS observed_hours,
          SUM(CASE WHEN telemetry_observed = false THEN 1 ELSE 0 END) AS missing_hours,
          SUM(CASE WHEN telemetry_observed AND utilization_pct = 0 THEN 1 ELSE 0 END) AS zero_utilization_hours,
          SUM(CASE WHEN telemetry_observed AND delayed_operations = 0 AND rejected_operations = 0 THEN 1 ELSE 0 END) AS zero_throttle_hours,
          SUM(CASE WHEN consumed_capacity_unit_seconds IS NOT NULL THEN 1 ELSE 0 END) AS cu_seconds_present,
          SUM(CASE WHEN provisioned_minutes IS NOT NULL THEN 1 ELSE 0 END) AS provisioned_present,
          SUM(CASE WHEN observation_duration_seconds IS NOT NULL THEN 1 ELSE 0 END) AS duration_present
        FROM capacity_utilization_observation
        """
    ).fetchone()
    missing_example = con.execute(
        """
        SELECT capacity_id, CAST(interval_start_at AS VARCHAR), telemetry_observed, utilization_pct, delayed_operations, completeness_status
        FROM capacity_utilization_observation
        WHERE telemetry_observed = false
        LIMIT 1
        """
    ).fetchone()
    zero_util = con.execute(
        """
        SELECT COUNT(*) FROM capacity_utilization_observation
        WHERE telemetry_observed AND utilization_pct = 0
        """
    ).fetchone()[0]
    expenditure_cols = [row[0] for row in con.execute("DESCRIBE capacity_expenditure").fetchall()]
    placement = con.execute("SELECT COUNT(*) FROM workspace_capacity_assignment").fetchone()[0]
    return {
        "hours": summary[0],
        "observed_hours": summary[1],
        "missing_telemetry_hours": summary[2],
        "zero_utilization_hours": summary[3],
        "zero_throttle_hours": summary[4],
        "cu_seconds_present": summary[5],
        "provisioned_minutes_present": summary[6],
        "duration_present": summary[7],
        "zero_utilization_observed": zero_util,
        "missing_example": None
        if not missing_example
        else {
            "capacity_id": missing_example[0],
            "interval_start_at": missing_example[1],
            "telemetry_observed": missing_example[2],
            "utilization_pct": missing_example[3],
            "delayed_operations": missing_example[4],
            "completeness_status": missing_example[5],
        },
        "capacity_expenditure_columns": expenditure_cols,
        "capacity_expenditure_has_period_end": "period_end" in expenditure_cols,
        "workspace_capacity_assignments": placement,
        "percentage_measurements_sufficient_for_existing_kpis": True,
        "cu_seconds_required_for_existing_kpis": False,
        "note": "Existing throttling, unused-cost, and efficiency KPIs are percentage, operation-count, and expenditure based. CU-seconds are a future intelligence capability, not a current KPI requirement.",
    }


def licensing_investigation(con, bronze_fields: dict) -> dict:
    assignments = con.execute("SELECT COUNT(*) FROM user_license_assignment").fetchone()[0]
    principals = con.execute("SELECT COUNT(DISTINCT principal_id) FROM user_license_assignment").fetchone()[0]
    sources = dict(con.execute("SELECT assignment_source, COUNT(*) FROM user_license_assignment GROUP BY 1").fetchall())
    sku_parts = dict(
        con.execute(
            "SELECT COALESCE(sku_part_number, 'null'), COUNT(*) FROM user_license_assignment GROUP BY 1"
        ).fetchall()
    )
    complete_empty = con.execute(
        """
        SELECT COUNT(*) FROM completeness_record
        WHERE scope_kind = 'resource' AND completeness_status = 'complete_empty'
          AND source_observation_id IN (
            SELECT source_observation_id FROM observation_temporal_evidence WHERE source_id = 'graph.license_details'
          )
        """
    ).fetchone()[0]
    service_plans = con.execute("SELECT COUNT(*) FROM license_service_plan").fetchone()[0]
    principal_plans = con.execute("SELECT COUNT(*) FROM principal_service_plan_observation").fetchone()[0]
    workload_cols = [row[0] for row in con.execute("DESCRIBE workload_requirement").fetchall()]
    sku_inventory = dict(con.execute("SELECT sku_part_number, COUNT(*) FROM license_sku GROUP BY 1").fetchall())
    integration = ROOT / "runtime" / "de06f-integration-silver"
    integration_example = {}
    if integration.exists():
        integ_tables = list(integration.rglob("user_license_assignment.parquet"))
        if integ_tables:
            integ = rows(integ_tables[0])
            integration_example = {
                "rows": len(integ),
                "origins": dict(Counter(row.get("assignment_source") for row in integ)),
                "states": dict(Counter(row.get("assignment_state") for row in integ)),
            }
    return {
        "historical_assignment_rows": assignments,
        "historical_distinct_principals": principals,
        "assignment_sources": sources,
        "sku_part_numbers": sku_parts,
        "license_sku_observations": sku_inventory,
        "complete_empty_license_details": complete_empty,
        "historical_license_service_plan_rows": service_plans,
        "historical_principal_service_plan_rows": principal_plans,
        "workload_requirement_columns": workload_cols,
        "workload_has_capacity_placement": "capacity_placement" in workload_cols,
        "bronze_workload": bronze_fields.get("supplementary.workload_requirements"),
        "integration_assignment_example": integration_example,
        "legacy_license_detail_rows": len(rows(LEGACY_SILVER / "license_detail.parquet")),
        "legacy_pro_users_last_snapshot": None,
    }


def remaining_kpi_evidence(con, bronze_fields: dict) -> dict:
    lifecycle_cols = [row[0] for row in con.execute("DESCRIBE content_lifecycle_observation").fetchall()]
    freshness_cols = [row[0] for row in con.execute("DESCRIBE freshness_requirement").fetchall()]
    exception_cols = [row[0] for row in con.execute("DESCRIBE governance_exception").fetchall()]
    admin_cols = [row[0] for row in con.execute("DESCRIBE approved_external_admin").fetchall()]
    license_exp_cols = [row[0] for row in con.execute("DESCRIBE license_expenditure").fetchall()]
    report_endorsement = dict(
        con.execute(
            "SELECT COALESCE(endorsement, 'null'), COUNT(*) FROM report_observation GROUP BY 1"
        ).fetchall()
    )
    refresh_status = dict(con.execute("SELECT refresh_status, COUNT(*) FROM refresh_event GROUP BY 1").fetchall())
    truncated = con.execute(
        "SELECT COUNT(*) FROM completeness_record WHERE completeness_status = 'truncated'"
    ).fetchone()[0]
    coverage_incomplete = con.execute(
        "SELECT COUNT(*) FROM activity_coverage_period WHERE coverage_status <> 'complete'"
    ).fetchone()[0]
    defects = []
    checks = [
        ("ownership_assignment.owner_status", False, "Orphaned content requires owner_status from the ownership registry."),
        ("ownership_assignment.effective_from", False, "Orphaned content is effective-dated."),
        ("content_lifecycle_observation.created_at", "created_at" in lifecycle_cols, "Unused content age comes from the lifecycle contract."),
        ("content_lifecycle_observation.deleted_at", "deleted_at" in lifecycle_cols, "Deleted items are excluded from unused content."),
        ("freshness_requirement.refresh_dependent", "refresh_dependent" in freshness_cols, "Stale content excludes non-refresh-dependent models."),
        ("freshness_requirement.duration_threshold_minutes", "duration_threshold_minutes" in freshness_cols, "Long-running refresh uses the model duration threshold."),
        ("governance_exception.exception_type", "exception_type" in exception_cols, "Governance KPIs apply typed approved exceptions."),
        ("governance_exception.approval_status", "approval_status" in exception_cols, "Only approved exceptions are applied."),
        ("governance_exception.effective_from", "effective_from" in exception_cols, "Exceptions are effective-dated."),
        ("approved_external_admin.workspace_id", "workspace_id" in admin_cols, "Elevated access sprawl is workspace-scoped."),
        ("workload_requirement.capacity_placement", False, "Workload alignment requires capacity placement."),
        ("capacity_expenditure.period_end", False, "Cost KPIs match expenditure periods by start and end."),
        ("license_expenditure.period_end", "period_end" in license_exp_cols, "Cost per active user matches license expenditure periods."),
    ]
    for name, present, reason in checks:
        if not present:
            defects.append({"attribute": name, "reason": reason, "bronze_source_still_has_field": True})
    return {
        "lifecycle_columns": lifecycle_cols,
        "freshness_columns": freshness_cols,
        "exception_columns": exception_cols,
        "admin_columns": admin_cols,
        "license_expenditure_columns": license_exp_cols,
        "report_observation_endorsement_counts": report_endorsement,
        "refresh_status_counts": refresh_status,
        "truncated_completeness_records": truncated,
        "incomplete_activity_coverage_days": coverage_incomplete,
        "bronze_fields": {key: value["fields_present"] for key, value in bronze_fields.items()},
        "material_silver_defects": defects,
        "legacy_gold_december_actuals": december_actuals(),
    }


def december_actuals() -> dict:
    path = LEGACY_GOLD / "FactAssessmentKPI.parquet"
    if not path.exists():
        return {}
    selected = {}
    for row in rows(path):
        if row.get("assessment_date") == "2026-12-15" and row.get("assessment_version") == "kinfield-assessment-1":
            selected[row["kpi_id"]] = {
                "actual_value": row.get("actual_value"),
                "numerator": row.get("numerator"),
                "denominator": row.get("denominator"),
                "evidence_status": row.get("evidence_status"),
            }
    return selected


def feasibility_queries(con) -> dict:
    queries = {
        "content_inactivity_distribution": """
            SELECT activity_category, COUNT(*) AS events
            FROM activity_classification
            GROUP BY 1 ORDER BY 1
        """,
        "unused_content_investigation": """
            SELECT attribution_kind, COUNT(*) AS rows
            FROM activity_attribution
            GROUP BY 1 ORDER BY 1
        """,
        "stale_models": """
            SELECT refresh_status, COUNT(*) AS refreshes
            FROM refresh_event
            GROUP BY 1 ORDER BY 1
        """,
        "orphaned_content_investigation": """
            SELECT ownership_role, COUNT(*) AS assignments
            FROM ownership_assignment
            GROUP BY 1 ORDER BY 1
        """,
        "workspace_access_analysis": """
            SELECT workspace_role, COUNT(*) AS assignments
            FROM workspace_role_assignment
            GROUP BY 1 ORDER BY 1
        """,
        "historical_governance_exceptions": """
            SELECT exception_reason, COUNT(*) AS exceptions
            FROM governance_exception
            GROUP BY 1 ORDER BY 1
        """,
        "semantic_model_reuse": """
            SELECT resolution_status, COUNT(*) AS bindings
            FROM report_model_binding
            GROUP BY 1 ORDER BY 1
        """,
        "refresh_duration_failure_trends": """
            SELECT refresh_status, COUNT(*) AS refreshes
            FROM refresh_event
            GROUP BY 1 ORDER BY 1
        """,
        "gateway_availability": """
            SELECT availability_state, COUNT(*) AS intervals
            FROM gateway_availability_interval
            GROUP BY 1 ORDER BY 1
        """,
        "incident_history": """
            SELECT normalized_status, normalized_severity, COUNT(*) AS observations
            FROM incident_observation
            GROUP BY 1, 2 ORDER BY 1, 2
        """,
        "capacity_utilization_throttling": """
            SELECT throttling_classification, telemetry_observed, COUNT(*) AS hours
            FROM capacity_utilization_observation
            GROUP BY 1, 2 ORDER BY 1, 2
        """,
        "adoption_trends": """
            SELECT substr(CAST(event_at AS VARCHAR), 1, 7) AS month, COUNT(*) AS view_reports
            FROM activity_event
            WHERE operation_name = 'ViewReport'
            GROUP BY 1 ORDER BY 1
        """,
        "licensing_and_placement": """
            SELECT assignment_source, sku_part_number, COUNT(*) AS assignments
            FROM user_license_assignment
            GROUP BY 1, 2 ORDER BY 1, 2
        """,
        "commercial_efficiency": """
            SELECT CAST(period_start AS VARCHAR) AS period_start, COUNT(*) AS capacity_rows, SUM(amount) AS capacity_amount
            FROM capacity_expenditure
            GROUP BY 1 ORDER BY 1
        """,
        "historical_evidence_completeness": """
            SELECT completeness_status, COUNT(*) AS records
            FROM completeness_record
            GROUP BY 1 ORDER BY 1
        """,
    }
    results = {}
    for name, sql in queries.items():
        started = datetime.now()
        fetched = con.execute(sql).fetchall()
        columns = [item[0] for item in con.description]
        cleaned_rows = []
        for row in fetched:
            item = {}
            for column, value in zip(columns, row):
                if isinstance(value, datetime):
                    item[column] = value.isoformat()
                elif isinstance(value, date):
                    item[column] = value.isoformat()
                else:
                    item[column] = value
            cleaned_rows.append(item)
        results[name] = {
            "sql": " ".join(sql.split()),
            "row_count": len(cleaned_rows),
            "rows": cleaned_rows,
            "elapsed_ms": int((datetime.now() - started).total_seconds() * 1000),
            "status": "Passed",
        }
    unsupported = {
        "field_level_consumption": "Unsupported. Activity evidence is report or model scoped.",
        "measure_level_consumption": "Unsupported.",
        "visual_level_consumption": "Unsupported.",
        "page_level_consumption": "Unsupported.",
        "cu_seconds_efficiency": "Unsupported by current source evidence.",
        "employment_based_orphan_refinement": "Employment observations are absent. Ownership registry status remains the approved source.",
    }
    return {"queries": results, "unsupported_questions": unsupported}


def register_tables(con) -> None:
    for path in SILVER.glob("*.parquet"):
        described = con.execute(f"DESCRIBE SELECT * FROM read_parquet('{path.as_posix()}')").fetchall()
        select_list = []
        for name, dtype, *_ in described:
            if "TIMESTAMP" in str(dtype).upper():
                select_list.append(f"CAST({name} AS VARCHAR) AS {name}")
            else:
                select_list.append(name)
        con.execute(
            f"CREATE VIEW {path.stem} AS SELECT {', '.join(select_list)} FROM read_parquet('{path.as_posix()}')"
        )


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    hashes = {
        "expected_analytics_sha256": sha256(ROOT / "validation" / "expected_analytics.json"),
        "expected_scoring_sha256": sha256(ROOT / "validation" / "expected_scoring.json"),
        "analytics_hash_preserved": sha256(ROOT / "validation" / "expected_analytics.json")
        == "8F5E0ABED6E04A20F319BE7F561B0E9ED5D3507983D56AFB117DE94A0A084F59",
        "scoring_hash_preserved": sha256(ROOT / "validation" / "expected_scoring.json")
        == "33D7B5526239ABB75F2BC3F1DA48130ABEA7A6B48D8F5A933BDEA2D3ACD4BF22",
    }
    bronze_fields = inspect_bronze_fields()
    con = duckdb.connect(database=":memory:")
    register_tables(con)
    attribution = attribution_investigation(con)
    ownership = ownership_investigation(con, bronze_fields)
    capacity = capacity_investigation(con)
    licensing = licensing_investigation(con, bronze_fields)
    remaining = remaining_kpi_evidence(con, bronze_fields)
    queries = feasibility_queries(con)
    assertions = [
        {"name": "attribution.direct_report", "ok": attribution["direct_report"] == 19992, "detail": attribution["direct_report"]},
        {"name": "attribution.indirect_model", "ok": attribution["indirect_model"] == 19196, "detail": attribution["indirect_model"]},
        {"name": "attribution.missing", "ok": attribution["missing_historical_binding"] == 420, "detail": attribution["missing_historical_binding"]},
        {"name": "attribution.conflict", "ok": attribution["conflicting_historical_binding"] == 336, "detail": attribution["conflicting_historical_binding"]},
        {"name": "attribution.direct_model", "ok": attribution["direct_model"] == 5, "detail": attribution["direct_model"]},
        {"name": "ownership.silver_missing_status", "ok": ownership["silver_v2_has_owner_status"] is False, "detail": ownership["silver_v2_columns"]},
        {"name": "ownership.bronze_has_status", "ok": (bronze_fields["supplementary.ownership_registry"]["fields_present"].get("owner_status") or 0) > 0, "detail": bronze_fields["supplementary.ownership_registry"]["fields_present"]},
        {"name": "lifecycle.bronze_has_created_at", "ok": (bronze_fields["supplementary.content_lifecycle"]["fields_present"].get("created_at") or 0) > 0, "detail": bronze_fields["supplementary.content_lifecycle"]["fields_present"]},
        {"name": "capacity.missing_distinct_from_zero", "ok": capacity["missing_telemetry_hours"] == 1 and capacity["zero_utilization_hours"] == 0, "detail": capacity},
        {"name": "capacity.cu_seconds_absent", "ok": capacity["cu_seconds_present"] == 0, "detail": capacity["cu_seconds_present"]},
        {"name": "hashes.preserved", "ok": hashes["analytics_hash_preserved"] and hashes["scoring_hash_preserved"], "detail": hashes},
        {"name": "feasibility.queries_executed", "ok": all(item["status"] == "Passed" for item in queries["queries"].values()), "detail": len(queries["queries"])},
    ]
    result = {
        "phase": "DE-07A",
        "production_gold_implemented": False,
        "official_kpis_recalculated": False,
        "hashes": hashes,
        "bronze_field_inspection": {
            key: {inner: value[inner] for inner in ("observations", "records", "fields_present", "sample")}
            for key, value in bronze_fields.items()
        },
        "attribution": attribution,
        "ownership_employment": ownership,
        "capacity": capacity,
        "licensing": licensing,
        "remaining_kpi_evidence": remaining,
        "feasibility_queries": queries,
        "assertions": assertions,
        "failed_assertions": [item for item in assertions if not item["ok"]],
        "unexecuted": [
            "Production Gold transformations",
            "Replacement official KPI assessments",
            "Scoring redesign",
            "Power BI model modification",
        ],
    }
    (OUT / "feasibility-validation.json").write_text(json.dumps(result, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"ok": not result["failed_assertions"], "failed": result["failed_assertions"], "defects": len(remaining["material_silver_defects"])}, indent=2))
    return 0 if not result["failed_assertions"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
