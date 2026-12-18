"""Independent analytical checks. Does not import production KPI functions."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import duckdb
import pyarrow.parquet as pq

from reference_actuals import recompute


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
    by_key = {(row["assessment_date"], row["kpi_id"]): row for row in rows}
    reference = recompute(output / "silver", config)
    failures = []
    unverified = []
    if len(rows) != 154:
        failures.append(f"expected 154 KPI rows, found {len(rows)}")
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
                    if item.get("assessment_date") == day and item.get("kpi_id") == kpi_id and item.get("contribution_role") == "numerator"
                ]
                if kpi_id == "elevated_access_sprawl":
                    matched = [item for item in matched if item.get("entity_type") == "workspace"]
                if int(row["numerator"]) != len(matched):
                    failures.append(f"{day} {kpi_id} numerator {row['numerator']} != {len(matched)} contributing rows")
    for day in config["assessment_dates"]:
        for kpi in config["kpis"]:
            if kpi["id"] not in reference.get(day, {}):
                unverified.append(f"{day} {kpi['id']}")
        ratio = by_key.get((day, "consumption_to_creation_ratio"))
        if ratio and ratio["denominator"] == 0 and ratio["numerator"] and ratio["actual_value"] is not None:
            failures.append(f"{day} ratio must stay undefined when creation is zero")
        unused = by_key.get((day, "unused_content_rate"))
        if unused and unused["denominator"] == 0 and unused["actual_value"] is not None:
            failures.append(f"{day} unused content must not invent a rate from a zero denominator")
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
        for day in config["assessment_dates"]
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
