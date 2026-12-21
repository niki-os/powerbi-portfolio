"""Independent analytical checks. Does not import production KPI functions."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import duckdb
import pyarrow.parquet as pq

from reference_actuals import recompute


def _matrix_key(row, config) -> str:
    if row.get("assessment_version") == config["assessment_version"]:
        return row["assessment_date"]
    return f"{row['assessment_date']}|{row['assessment_version']}"


COUNT_KPIS = {
    "unused_content_rate",
    "stale_content_rate",
    "orphaned_content_rate",
    "individual_access_policy_violation_rate",
    "personal_workspace_sharing_rate",
    "non_compliant_workspace_rate",
    "elevated_access_sprawl",
    "refresh_failure_rate",
    "long_running_refresh_rate",
    "model_reuse_rate",
    "gateway_dependency_rate",
    "incident_frequency",
    "active_monthly_users",
    "endorsed_content_consumption",
    "workload_to_license_alignment",
}


def _close(left, right) -> bool:
    if left is None or right is None:
        return left is None and right is None
    return abs(float(left) - float(right)) <= 0.0001


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    output = Path(args[0]) if args else Path("runtime") / "analytics"
    project = Path(__file__).resolve().parents[1]
    config = json.loads((project / "config" / "analytics.json").read_text(encoding="utf-8"))
    gold = output / "gold" / "FactAssessmentKPI.parquet"
    if not gold.is_file():
        print(f"Missing {gold.name}", file=sys.stderr)
        return 2
    counted = duckdb.sql(f"select count(*) from read_parquet('{gold.as_posix()}')").fetchall()[0][0]
    rows = pq.read_table(gold).to_pylist()
    if counted != len(rows):
        print("DuckDB and PyArrow row counts differ.", file=sys.stderr)
        return 1
    contributions = pq.read_table(output / "gold" / "FactKPIContribution.parquet").to_pylist()
    by_key = {( _matrix_key(row, config), row["kpi_id"]): row for row in rows}
    reference = recompute(output / "silver", config)
    failures = []
    unverified = []
    expected_rows = 22 * len(config.get("assessment_runs") or config["assessment_dates"])
    if len(rows) != expected_rows:
        failures.append(f"expected {expected_rows} KPI rows, found {len(rows)}")
    independently_checked = {kpi["id"] for kpi in config["kpis"]}
    for day, expected in reference.items():
        for kpi_id in independently_checked:
            row = by_key.get((day, kpi_id))
            if row is None:
                failures.append(f"missing {day} {kpi_id}")
                continue
            want = expected[kpi_id]
            if row["evidence_status"] != want["status"]:
                failures.append(f"{day} {kpi_id} status {row['evidence_status']} != {want['status']}")
            if want["actual"] is None:
                if row["actual_value"] is not None and want["status"] not in {"insufficient"}:
                    failures.append(f"{day} {kpi_id} actual should be empty")
            elif row["actual_value"] is None or abs(float(row["actual_value"]) - float(want["actual"])) > 0.0001:
                failures.append(f"{day} {kpi_id} actual {row['actual_value']} != {want['actual']}")
            if row.get("evidence_coverage") is None:
                failures.append(f"{day} {kpi_id} coverage is missing")
            if kpi_id in COUNT_KPIS and row.get("numerator") is not None:
                matched = [
                    item
                    for item in contributions
                    if item.get("assessment_date") == row["assessment_date"]
                    and item.get("assessment_version") == row["assessment_version"]
                    and item.get("kpi_id") == kpi_id
                    and item.get("contribution_role") == "numerator"
                ]
                if kpi_id == "elevated_access_sprawl":
                    matched = [item for item in matched if item.get("entity_type") == "workspace"]
                if int(row["numerator"]) != len(matched):
                    failures.append(f"{day} {kpi_id} numerator {row['numerator']} != {len(matched)} contributing rows")
    for day in reference:
        for kpi in config["kpis"]:
            if kpi["id"] not in reference.get(day, {}):
                unverified.append(f"{day} {kpi['id']}")
        ratio = by_key.get((day, "consumption_to_creation_ratio"))
        if ratio and ratio["denominator"] == 0 and ratio["numerator"] and ratio["actual_value"] is not None:
            failures.append(f"{day} ratio must stay undefined when creation is zero")
        unused = by_key.get((day, "unused_content_rate"))
        if unused and unused["denominator"] == 0 and unused["actual_value"] is not None:
            failures.append(f"{day} unused content must not invent a rate from a zero denominator")
    original_august = by_key.get(("2026-08-31", "unused_content_rate"))
    restated_august = by_key.get(("2026-08-31|kinfield-assessment-1-restated", "unused_content_rate"))
    if original_august and original_august["evidence_status"] != "insufficient":
        failures.append("original August unused content must remain insufficient")
    if restated_august and restated_august["assessment_version"] == original_august.get("assessment_version"):
        failures.append("restated August must not reuse the original assessment version")
    if original_august and restated_august and original_august.get("evidence_cutoff") == restated_august.get("evidence_cutoff"):
        failures.append("original and restated August cutoffs must differ")
    coverage = pq.read_table(output / "silver" / "activity_coverage_day.parquet").to_pylist()
    recovered = next((row for row in coverage if row.get("activity_date") == "2026-08-15"), None)
    if not recovered or not recovered.get("covered") or recovered.get("available_at") != "2026-09-10T00:00:00Z":
        failures.append("recovered August 15 activity is missing or has the wrong availability timestamp")
    licenses = pq.read_table(output / "silver" / "license_detail.parquet").to_pylist()
    if not any(row.get("snapshot_date") == "2026-06-30" and row.get("sku_part_number") is None for row in licenses):
        failures.append("empty license responses were not retained as unlicensed observations")
    permissions = pq.read_table(output / "silver" / "item_permission.parquet").to_pylist()
    if not any(row.get("observation_kind") == "empty" for row in permissions):
        failures.append("empty permission observations are missing")
    ownership = pq.read_table(output / "silver" / "ownership.parquet").to_pylist()
    if not any(row.get("owner_status") == "absent" for row in ownership):
        failures.append("confirmed absent ownership is missing")
    lifecycle = pq.read_table(output / "silver" / "content_lifecycle.parquet").to_pylist()
    if not lifecycle:
        failures.append("content lifecycle evidence is missing")
    exceptions = pq.read_table(output / "silver" / "governance_exception.parquet").to_pylist()
    if not any(row.get("approval_status") == "revoked" for row in exceptions) or not any(row.get("effective_to") for row in exceptions):
        failures.append("effective-dated exceptions are incomplete")
    access = pq.read_table(output / "silver" / "access_assignment.parquet").to_pylist()
    users = {row["user_id"]: row for row in pq.read_table(output / "silver" / "user_snapshot.parquet").to_pylist() if row.get("snapshot_date") == "2026-07-31"}
    guest_admins = [
        row for row in access
        if row.get("snapshot_date") == "2026-07-31" and row.get("access_right") == "Admin" and users.get(row.get("principal_id"), {}).get("user_type") == "Guest"
    ]
    if not guest_admins:
        failures.append("July unauthorized guest administrator evidence is missing")
    intervals = pq.read_table(output / "silver" / "gateway_interval.parquet").to_pylist()
    if sum(1 for row in intervals if row.get("state") == "unavailable" and str(row.get("interval_start")).startswith("2026-08-20")) < 16:
        failures.append("August production gateway outage evidence is missing")
    hours = pq.read_table(output / "silver" / "capacity_hour.parquet").to_pylist()
    if sum(int(row.get("rejected_operations") or 0) for row in hours if str(row.get("hour_start")).startswith("2026-11")) <= 100:
        failures.append("November rejected-operation evidence is missing")
    incidents = pq.read_table(output / "silver" / "incident.parquet").to_pylist()
    severe = next((row for row in incidents if row.get("incident_id") == "INC-004"), None)
    if not severe or not (str(severe.get("opened_time")) <= "2026-11-30" < str(severe.get("resolved_time"))):
        failures.append("November severity-1 incident evidence is missing")
    report = {
        "rows": len(rows),
        "failures": failures,
        "independently_checked_kpis": sorted(independently_checked),
        "not_independently_recomputed": unverified,
    }
    (output / "analytics-validation-results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    expected = {
        day: {
            kpi["id"]: {
                "actual_value": reference[day][kpi["id"]]["actual"],
                "evidence_status": reference[day][kpi["id"]]["status"],
                "numerator": by_key[(day, kpi["id"])]["numerator"],
                "denominator": by_key[(day, kpi["id"])]["denominator"],
                "evidence_coverage": by_key[(day, kpi["id"])]["evidence_coverage"],
                "official_eligible": by_key[(day, kpi["id"])]["official_eligible"],
            }
            for kpi in config["kpis"]
        }
        for day in reference
    }
    (project / "validation" / "expected_analytics.json").write_text(json.dumps(expected, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if failures or unverified:
        print("Analytical checks failed:")
        for item in (failures + unverified)[:40]:
            print(f"- {item}")
        return 1
    print(f"Independent checks passed for {len(rows)} KPI-assessment combinations.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
