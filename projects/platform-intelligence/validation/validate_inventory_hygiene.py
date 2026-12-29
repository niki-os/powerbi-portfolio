"""Independently check Inventory Hygiene diagnostic facts against Silver evidence."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pyarrow.parquet as pq

from reference_inventory import recompute


def _key(row, config) -> str:
    if row.get("assessment_version") == config["assessment_version"]:
        return row["assessment_date"]
    return f"{row['assessment_date']}|{row['assessment_version']}"


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    output = Path(args[0]) if args else Path("runtime") / "analytics"
    project = Path(__file__).resolve().parents[1]
    config = json.loads((project / "config" / "analytics.json").read_text(encoding="utf-8"))
    gold = output / "gold"
    inventory = pq.read_table(gold / "FactInventoryItem.parquet").to_pylist()
    freshness = pq.read_table(gold / "FactModelFreshness.parquet").to_pylist()
    bindings = pq.read_table(gold / "FactReportModelBinding.parquet").to_pylist()
    kpis = pq.read_table(gold / "FactAssessmentKPI.parquet").to_pylist()
    expected = recompute(output / "silver", config)
    failures = []
    results = {}
    for key, want in expected.items():
        items = [row for row in inventory if _key(row, config) == key]
        models = [row for row in freshness if _key(row, config) == key]
        binds = [row for row in bindings if _key(row, config) == key]
        unused = [row for row in items if row.get("usage_classification_key") == "eligible_unused"]
        eligible = [row for row in items if row.get("unused_kpi_eligible")]
        orphans = [row for row in items if row.get("official_orphan")]
        assessed = [row for row in items if row.get("ownership_assessed")]
        stale = [row for row in models if row.get("stale_status")]
        refresh_eligible = [row for row in models if row.get("refresh_kpi_eligible")]
        affected = {row.get("report_id") for row in binds if row.get("stale_status") and row.get("report_id")}
        got = {
            "inventory_items": len({row["item_id"] for row in items}),
            "unused": len(unused),
            "eligible": len(eligible),
            "new": sum(1 for row in items if row.get("usage_classification_key") == "new_content"),
            "insufficient_usage": sum(1 for row in items if row.get("usage_classification_key") == "insufficient_evidence"),
            "outside_scope": sum(1 for row in items if row.get("usage_classification_key") == "outside_scope"),
            "orphans": len(orphans),
            "ownership_assessed": len(assessed),
            "no_active_employee_owner": sum(1 for row in items if row.get("no_active_employee_owner") is True),
            "approved_non_person": sum(1 for row in items if row.get("ownership_classification_key") == "valid_approved_non_person"),
            "missing_ownership": sum(1 for row in items if row.get("ownership_evidence_status") == "missing_ownership"),
            "stale": len(stale),
            "fresh": sum(1 for row in models if row.get("freshness_classification_key") == "fresh"),
            "refresh_eligible": len(refresh_eligible),
            "insufficient_refresh": sum(1 for row in models if row.get("refresh_dependent") and row.get("freshness_classification_key") == "insufficient_evidence"),
            "affected_reports": len(affected),
            "unbound_stale_models": sum(1 for row in binds if row.get("stale_status") and not row.get("has_associated_report")),
            "never_consumed": sum(1 for row in items if row.get("never_consumed")),
            "exact_inactivity": sum(1 for row in items if row.get("inactivity_evidence_classification") in {"exact", "never_consumed"}),
            "bounded_inactivity": sum(1 for row in items if row.get("inactivity_evidence_classification") == "bounded"),
            "unknown_inactivity": sum(1 for row in items if row.get("inactivity_evidence_classification") not in {"exact", "never_consumed", "bounded"}),
        }
        got_inactivity = {}
        for row in items:
            key_name = row.get("inactivity_classification_key") or "unknown"
            got_inactivity[key_name] = got_inactivity.get(key_name, 0) + 1
        if got_inactivity != want.get("inactivity_buckets"):
            failures.append(f"{key} inactivity buckets {got_inactivity} != {want.get('inactivity_buckets')}")
        if any(row.get("inactivity_evidence_classification") in {"bounded", "unknown", "insufficient_evidence"} and row.get("inactivity_classification_key") in {"le_30", "d31_60", "d61_90", "d91_180", "d181_365"} and (row.get("minimum_confirmed_inactivity_age_days") or 0) < 366 for row in items):
            failures.append(f"{key} bounded or unknown inactivity was assigned an exact bucket without unambiguous evidence")
        if any(row.get("never_consumed") and row.get("inactivity_evidence_classification") != "never_consumed" for row in items):
            failures.append(f"{key} never-consumed indicator does not match the evidence classification")
        if any(row.get("last_maintenance_activity_at") and row.get("last_qualifying_consumption_at") == row.get("last_maintenance_activity_at") and row.get("last_qualifying_consumption_operation") in {"RefreshDataset", "EditReport", "CreateReport"} for row in items):
            failures.append(f"{key} maintenance or authoring was treated as consumption")
        results[key] = got
        for field, value in got.items():
            if value != want[field]:
                failures.append(f"{key} {field} {value} != {want[field]}")
        if len(items) != len({row["assessment_item_key"] for row in items}):
            failures.append(f"{key} inventory grain is not unique")
        if any(row.get("item_age_days") is not None and row["item_age_days"] < 0 and row.get("age_bucket_key") != "unknown" for row in items):
            failures.append(f"{key} negative ages were not classified Unknown")
        if any(row.get("created_at") in {None, ""} and row.get("age_bucket_key") != "unknown" for row in items):
            failures.append(f"{key} missing creation dates were not classified Unknown")
        kpi_unused = next(row for row in kpis if _key(row, config) == key and row["kpi_id"] == "unused_content_rate")
        kpi_stale = next(row for row in kpis if _key(row, config) == key and row["kpi_id"] == "stale_content_rate")
        kpi_orphan = next(row for row in kpis if _key(row, config) == key and row["kpi_id"] == "orphaned_content_rate")
        if kpi_unused["evidence_status"] == "available":
            if int(kpi_unused["numerator"]) != got["unused"] or int(kpi_unused["denominator"]) != got["eligible"]:
                failures.append(f"{key} unused diagnostic population does not reconcile to the official KPI")
        elif got["eligible"] != 0 or got["unused"] != 0:
            failures.append(f"{key} unused diagnostics assigned eligible unused status while the official KPI is not available")
        if int(kpi_stale["numerator"] or 0) != got["stale"] or int(kpi_stale["denominator"] or 0) != got["refresh_eligible"]:
            failures.append(f"{key} stale diagnostic population does not reconcile to the official KPI")
        if int(kpi_orphan["numerator"] or 0) != got["orphans"] or int(kpi_orphan["denominator"] or 0) != got["ownership_assessed"]:
            failures.append(f"{key} orphan diagnostic population does not reconcile to the official KPI")
        if any(row.get("ownership_evidence_status") == "missing_ownership" and row.get("official_orphan") for row in items):
            failures.append(f"{key} missing ownership was classified as a confirmed orphan")
        if any(row.get("has_associated_report") is False and not row.get("model_id") for row in binds):
            failures.append(f"{key} unbound model rows are missing a model id")
    original = results.get("2026-08-31")
    restated = results.get("2026-08-31|kinfield-assessment-1-restated")
    if original and restated and original["unused"] == restated["unused"] and original["eligible"] == restated["eligible"]:
        failures.append("original and restated August unused diagnostics must remain independently reproducible")
    report = {"failures": failures, "assessments": results}
    (project / "validation" / "inventory-hygiene-validation-results.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if failures:
        print("Inventory Hygiene checks failed:")
        for item in failures[:40]:
            print(f"- {item}")
        return 1
    print(f"Independent Inventory Hygiene checks passed for {len(results)} assessments.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
