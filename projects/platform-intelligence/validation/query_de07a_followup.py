"""DE-07A follow-up feasibility queries. Non-production."""

from __future__ import annotations

import json
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
SILVER = ROOT / "runtime" / "de06f-historical-silver" / "kinfield-evidence-4" / "silver-schema-0" / "current" / "tables"
OUT = ROOT / "docs" / "engineering" / "de07a-evidence" / "followup-queries.json"


def view(con, name: str) -> None:
    path = (SILVER / f"{name}.parquet").as_posix()
    described = con.execute(f"DESCRIBE SELECT * FROM read_parquet('{path}')").fetchall()
    select_list = []
    for col, dtype, *_ in described:
        if "TIMESTAMP" in str(dtype).upper() or str(dtype).upper() == "DATE":
            select_list.append(f"CAST({col} AS VARCHAR) AS {col}")
        else:
            select_list.append(col)
    con.execute(f"CREATE VIEW {name} AS SELECT {', '.join(select_list)} FROM read_parquet('{path}')")


def q(con, sql: str):
    relation = con.execute(sql)
    columns = [item[0] for item in relation.description]
    return [dict(zip(columns, row)) for row in relation.fetchall()]


def main() -> None:
    con = duckdb.connect(":memory:")
    for name in [
        "activity_event",
        "activity_attribution",
        "activity_classification",
        "report_model_binding",
        "report",
        "unresolved_reference",
        "ownership_assignment",
        "content_lifecycle_observation",
        "user_license_assignment",
        "workspace_role_assignment",
        "workspace_observation",
        "workspace_capacity_assignment",
        "license_sku",
        "principal_service_plan_observation",
        "capacity_utilization_observation",
        "capacity_expenditure",
        "license_expenditure",
        "refresh_event",
        "freshness_requirement",
        "governance_exception",
        "approved_external_admin",
        "workload_requirement",
        "completeness_record",
        "directory_principal_observation",
        "directory_principal",
    ]:
        view(con, name)

    results = {
        "missing_binding_reports": q(
            con,
            """
            SELECT e.report_id, COUNT(*) AS events, COUNT(DISTINCT e.model_id) AS event_models,
                   MIN(e.event_at) AS first_event, MAX(e.event_at) AS last_event
            FROM activity_attribution a
            JOIN activity_event e ON e.activity_event_id = a.activity_event_id
            WHERE a.attribution_kind = 'missing_historical_binding'
            GROUP BY 1
            ORDER BY events DESC
            """,
        ),
        "missing_binding_event_models": q(
            con,
            """
            SELECT e.model_id, COUNT(*) AS events, COUNT(DISTINCT e.report_id) AS reports
            FROM activity_attribution a
            JOIN activity_event e ON e.activity_event_id = a.activity_event_id
            WHERE a.attribution_kind = 'missing_historical_binding'
            GROUP BY 1
            ORDER BY events DESC
            """,
        ),
        "conflict_binding_models_for_report": q(
            con,
            """
            SELECT r.report_id, b.model_id, b.resolution_status, COUNT(*) AS observations
            FROM report_model_binding b
            JOIN report r ON r.report_key = b.report_key
            WHERE r.report_id = '9fcc9674-2d7d-524e-b94c-0b14cfdf858e'
            GROUP BY 1, 2, 3
            ORDER BY 2, 3
            """,
        ),
        "binding_effective_time_presence": q(
            con,
            """
            SELECT
              SUM(CASE WHEN effective_start_at IS NULL THEN 1 ELSE 0 END) AS null_effective_start,
              SUM(CASE WHEN effective_start_at IS NOT NULL THEN 1 ELSE 0 END) AS present_effective_start,
              COUNT(*) AS bindings
            FROM report_model_binding
            """,
        ),
        "unresolved_reference_sample": q(
            con,
            """
            SELECT * FROM unresolved_reference LIMIT 5
            """,
        ),
        "models_consumed_only_via_unresolved_events": q(
            con,
            """
            WITH unresolved_models AS (
              SELECT DISTINCT e.model_id
              FROM activity_attribution a
              JOIN activity_event e ON e.activity_event_id = a.activity_event_id
              WHERE a.attribution_kind IN ('missing_historical_binding', 'conflicting_historical_binding')
                AND e.model_id IS NOT NULL
            ),
            attributed_models AS (
              SELECT DISTINCT target_artifact_id AS model_id
              FROM activity_attribution
              WHERE attribution_kind IN ('indirect_model', 'direct_model')
                AND target_artifact_id IS NOT NULL
            )
            SELECT u.model_id,
                   CASE WHEN a.model_id IS NULL THEN true ELSE false END AS no_resolved_model_attribution
            FROM unresolved_models u
            LEFT JOIN attributed_models a ON a.model_id = u.model_id
            ORDER BY 1
            """,
        ),
        "license_assignment_principals": q(
            con,
            """
            SELECT COUNT(*) AS rows, COUNT(DISTINCT principal_id) AS principals,
                   COUNT(DISTINCT sku_part_number) AS skus
            FROM user_license_assignment
            """,
        ),
        "license_sku_columns": q(con, "DESCRIBE user_license_assignment"),
        "workspace_requirement_rows": q(con, "SELECT * FROM workload_requirement"),
        "freshness_rows": q(con, "SELECT * FROM freshness_requirement LIMIT 3"),
        "exception_rows": q(con, "SELECT * FROM governance_exception"),
        "admin_rows": q(con, "SELECT * FROM approved_external_admin"),
        "lifecycle_sample": q(con, "SELECT * FROM content_lifecycle_observation LIMIT 3"),
        "ownership_sample": q(con, "SELECT * FROM ownership_assignment LIMIT 3"),
        "capacity_expenditure_sample": q(con, "SELECT * FROM capacity_expenditure LIMIT 2"),
        "license_expenditure_sample": q(con, "SELECT * FROM license_expenditure LIMIT 2"),
        "refresh_duration_presence": q(
            con,
            """
            SELECT
              COUNT(*) AS refreshes,
              SUM(CASE WHEN started_at IS NOT NULL AND ended_at IS NOT NULL THEN 1 ELSE 0 END) AS both_timestamps,
              SUM(CASE WHEN refresh_status = 'Completed' THEN 1 ELSE 0 END) AS completed
            FROM refresh_event
            """,
        ),
        "directory_disabled_vs_ownership": q(
            con,
            """
            SELECT p.principal_id, o.account_enabled, o.evidence_availability_at
            FROM directory_principal p
            JOIN directory_principal_observation o ON o.principal_key = p.principal_key
            WHERE p.principal_id IN (
              '097c0861-482d-599a-9b03-0bc2955059c3',
              '042de3cf-c556-5f59-ba13-47c50786ca93'
            )
            ORDER BY p.principal_id, o.evidence_availability_at
            """,
        ),
        "capacity_zero_and_missing": q(
            con,
            """
            SELECT
              SUM(CASE WHEN telemetry_observed AND utilization_pct = 0 THEN 1 ELSE 0 END) AS observed_zero_utilization,
              SUM(CASE WHEN NOT telemetry_observed THEN 1 ELSE 0 END) AS missing_telemetry,
              SUM(CASE WHEN telemetry_observed AND delayed_operations = 0 AND rejected_operations = 0 THEN 1 ELSE 0 END) AS observed_zero_throttle,
              SUM(CASE WHEN consumed_capacity_unit_seconds IS NOT NULL THEN 1 ELSE 0 END) AS cu_seconds_present
            FROM capacity_utilization_observation
            """,
        ),
        "complete_empty_licenses": q(
            con,
            """
            SELECT scope_kind, completeness_status, COUNT(*) AS records
            FROM completeness_record
            WHERE CAST(scope_key AS VARCHAR) ILIKE '%license%'
               OR CAST(scope_kind AS VARCHAR) ILIKE '%license%'
               OR CAST(scope_key AS VARCHAR) ILIKE '%graph.%'
            GROUP BY 1, 2
            ORDER BY 1, 2
            """,
        ),
    }
    OUT.write_text(json.dumps(results, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps({key: (len(value) if isinstance(value, list) else value) for key, value in results.items()}, indent=2))


if __name__ == "__main__":
    main()
