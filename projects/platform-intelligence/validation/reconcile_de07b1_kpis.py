"""Reconcile legacy, starting DE-07B, corrected DE-07B.1, and independent KPI results."""

from __future__ import annotations

import json
from pathlib import Path

import pyarrow.parquet as pq

from platform_intelligence.gold_v2.io import read_parquet_rows, table_to_rows

PROJECT = Path(__file__).resolve().parents[1]
STARTING = PROJECT / "runtime" / "de07b1-starting-gold" / "tables"
CORRECTED = PROJECT / "runtime" / "de07b1-gold-v2" / "kinfield-evidence-4" / "gold-schema-0" / "current" / "tables"
LEGACY = Path(r"C:\Users\Niki2\AppData\Local\Temp\de07b-regression-analytics") / "gold" / "FactAssessmentKPI.parquet"
INDEPENDENT = PROJECT / "runtime" / "de07b1-independent-validation.json"
OUT = PROJECT / "runtime" / "de07b1-kpi-reconciliation.json"
KPIS = [
    "unused_content_rate",
    "stale_content_rate",
    "orphaned_content_rate",
    "individual_access_policy_violation_rate",
    "personal_workspace_sharing_rate",
    "non_compliant_workspace_rate",
    "elevated_access_sprawl",
]
AUGUST_GOVERNANCE = {
    "elevated_access_sprawl",
    "individual_access_policy_violation_rate",
    "non_compliant_workspace_rate",
}


def key(row: dict) -> tuple:
    return (str(row.get("assessment_date"))[:10], row.get("assessment_version"), row.get("kpi_id"))


def num(value):
    if value in {None, ""}:
        return None
    return float(value)


def disposition(legacy, starting, corrected) -> str:
    same_legacy = (
        num(legacy.get("numerator")) == num(corrected.get("numerator"))
        and num(legacy.get("denominator")) == num(corrected.get("denominator"))
        and (legacy.get("evidence_status") or legacy.get("status")) == corrected.get("evidence_status")
    )
    starting_diff = (
        num(starting.get("numerator")) != num(corrected.get("numerator"))
        or num(starting.get("denominator")) != num(corrected.get("denominator"))
        or starting.get("evidence_status") != corrected.get("evidence_status")
    )
    if same_legacy and not starting_diff:
        return "Exact agreement"
    if starting_diff and str(corrected.get("assessment_date"))[:10] == "2026-08-31" and corrected.get("kpi_id") in AUGUST_GOVERNANCE:
        return "Corrected historical selection"
    if same_legacy and starting_diff:
        return "Corrected evidence sufficiency"
    if not same_legacy:
        return "Expected corrected-evidence difference"
    return "Exact agreement"


def main() -> int:
    starting = {key(row): row for row in read_parquet_rows(STARTING / "fact_assessment_kpi.parquet")}
    corrected = {key(row): row for row in read_parquet_rows(CORRECTED / "fact_assessment_kpi.parquet")}
    legacy_rows = table_to_rows(pq.read_table(LEGACY))
    legacy = {key(row): row for row in legacy_rows if row.get("kpi_id") in KPIS}
    independent = {
        (row["assessment_date"], row["assessment_version"], row["kpi_id"]): row
        for row in json.loads(INDEPENDENT.read_text(encoding="utf-8"))["results"]
    }
    matrix = []
    unexplained = []
    for item_key, row in sorted(corrected.items()):
        old = legacy.get(item_key) or {}
        start = starting.get(item_key) or {}
        indep = independent.get(item_key) or {}
        record = {
            "assessment": f"{item_key[0]}|{item_key[1]}",
            "kpi_id": item_key[2],
            "legacy_numerator": old.get("numerator"),
            "starting_numerator": start.get("numerator"),
            "corrected_numerator": row.get("numerator"),
            "legacy_denominator": old.get("denominator"),
            "starting_denominator": start.get("denominator"),
            "corrected_denominator": row.get("denominator"),
            "legacy_actual": old.get("actual_value") if "actual_value" in old else old.get("actual"),
            "starting_actual": start.get("actual_value"),
            "corrected_actual": row.get("actual_value"),
            "legacy_status": old.get("evidence_status") or old.get("status"),
            "starting_status": start.get("evidence_status"),
            "corrected_status": row.get("evidence_status"),
            "legacy_official_eligible": old.get("official_eligible"),
            "starting_official_eligible": start.get("official_eligible"),
            "corrected_official_eligible": row.get("official_eligible"),
            "independent_numerator": indep.get("independent_numerator"),
            "independent_denominator": indep.get("independent_denominator"),
            "independent_actual": indep.get("independent_actual"),
            "independent_status": indep.get("independent_status"),
            "independent_match": indep.get("match"),
            "numeric_difference_vs_legacy": None
            if num(row.get("actual_value")) is None or num(old.get("actual_value") if "actual_value" in old else old.get("actual")) is None
            else num(row.get("actual_value")) - num(old.get("actual_value") if "actual_value" in old else old.get("actual")),
            "disposition": disposition(old, start, row),
        }
        if not indep.get("match"):
            unexplained.append(record)
        matrix.append(record)
    payload = {
        "ok": len(matrix) == 56 and not unexplained,
        "result_count": len(matrix),
        "unexplained": unexplained,
        "disposition_counts": {},
        "matrix": matrix,
    }
    for row in matrix:
        payload["disposition_counts"][row["disposition"]] = payload["disposition_counts"].get(row["disposition"], 0) + 1
    OUT.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"ok": payload["ok"], "result_count": payload["result_count"], "disposition_counts": payload["disposition_counts"]}, indent=2))
    return 0 if payload["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
