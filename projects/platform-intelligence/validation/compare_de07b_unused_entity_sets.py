"""Compare unused numerator entity identities with legacy Gold."""

from __future__ import annotations

import json
from pathlib import Path

import pyarrow.parquet as pq

from platform_intelligence.gold_v2.io import read_parquet_rows, table_to_rows

PROJECT = Path(__file__).resolve().parents[1]
GOLD = PROJECT / "runtime" / "de07b-gold-v2" / "kinfield-evidence-4" / "gold-schema-0" / "current" / "tables"
LEGACY = Path(r"C:\Users\Niki2\AppData\Local\Temp\de07a1-regression-analytics") / "gold" / "FactKPIContribution.parquet"


def main() -> None:
    v2 = read_parquet_rows(GOLD / "fact_kpi_contribution.parquet")
    legacy = table_to_rows(pq.read_table(LEGACY))
    rows = []
    for assessment_date, version in [
        ("2026-06-30", "kinfield-assessment-1"),
        ("2026-07-31", "kinfield-assessment-1"),
        ("2026-08-31", "kinfield-assessment-1-restated"),
        ("2026-09-30", "kinfield-assessment-1"),
        ("2026-10-31", "kinfield-assessment-1"),
        ("2026-11-30", "kinfield-assessment-1"),
        ("2026-12-15", "kinfield-assessment-1"),
    ]:
        v2_num = {row["entity_id"] for row in v2 if row["kpi_id"] == "unused_content_rate" and row["assessment_date"] == assessment_date and row["assessment_version"] == version and row["contribution_role"] == "numerator"}
        legacy_num = {row["entity_id"] for row in legacy if row.get("kpi_id") == "unused_content_rate" and str(row.get("assessment_date"))[:10] == assessment_date and row.get("assessment_version") == version and row.get("contribution_role") == "numerator"}
        rows.append(
            {
                "assessment": f"{assessment_date}|{version}",
                "match": v2_num == legacy_num,
                "only_v2": sorted(v2_num - legacy_num),
                "only_legacy": sorted(legacy_num - v2_num),
            }
        )
    print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
