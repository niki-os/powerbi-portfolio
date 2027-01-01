"""Compare candidate Gold v2 KPIs with authoritative legacy Gold."""

from __future__ import annotations

import json
from pathlib import Path

import pyarrow.parquet as pq

from platform_intelligence.gold_v2.io import read_parquet_rows, table_to_rows

PROJECT = Path(__file__).resolve().parents[1]
GOLD = PROJECT / "runtime" / "de07b-gold-v2" / "kinfield-evidence-4" / "gold-schema-0" / "current" / "tables"
LEGACY = Path(r"C:\Users\Niki2\AppData\Local\Temp\de07a1-regression-analytics") / "gold" / "FactAssessmentKPI.parquet"
KPIS = {
    "unused_content_rate",
    "stale_content_rate",
    "orphaned_content_rate",
    "individual_access_policy_violation_rate",
    "personal_workspace_sharing_rate",
    "non_compliant_workspace_rate",
    "elevated_access_sprawl",
}


def main() -> None:
    v2 = read_parquet_rows(GOLD / "fact_assessment_kpi.parquet")
    legacy = table_to_rows(pq.read_table(LEGACY))
    legacy_map = {(row["assessment_date"], row["assessment_version"], row["kpi_id"]): row for row in legacy if row["kpi_id"] in KPIS}
    rows = []
    for row in sorted(v2, key=lambda item: (item["assessment_date"], item["assessment_version"], item["kpi_id"])):
        key = (row["assessment_date"], row["assessment_version"], row["kpi_id"])
        old = legacy_map.get(key) or {}
        rows.append(
            {
                "assessment": f"{row['assessment_date']}|{row['assessment_version']}",
                "kpi_id": row["kpi_id"],
                "legacy_num": old.get("numerator"),
                "v2_num": row.get("numerator"),
                "legacy_den": old.get("denominator"),
                "v2_den": row.get("denominator"),
                "legacy_actual": old.get("actual_value"),
                "v2_actual": row.get("actual_value"),
                "legacy_status": old.get("evidence_status"),
                "v2_status": row.get("evidence_status"),
            }
        )
    print(json.dumps(rows, indent=2, default=str))
    life = read_parquet_rows(GOLD / "fact_content_lifecycle.parquet")
    for assessment in sorted({row["assessment_key"] for row in life}):
        subset = [row for row in life if row["assessment_key"] == assessment]
        print(
            assessment,
            "items",
            len(subset),
            "eligible",
            sum(1 for row in subset if row.get("historically_eligible")),
            "shared_usage",
            sum(1 for row in subset if row.get("usage_eligible")),
        )


if __name__ == "__main__":
    main()
