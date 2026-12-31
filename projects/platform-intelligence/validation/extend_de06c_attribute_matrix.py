"""Append independently validated DE-06C attributes to the Silver attribute matrix."""

from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs/engineering/de06c-evidence/attribute-validation-matrix.csv"
TARGET = ROOT / "docs/engineering/silver-v2-attribute-validation-matrix.csv"


def main() -> None:
    existing = [row for row in csv.DictReader(TARGET.open(encoding="utf-8")) if not str(row["metadata_attribute_identifier"]).startswith(("report.page.", "report.visual.", "report.filter.", "model.measure.Revenue", "model.relationship.sales-ship-date", "model.column.Gross"))]
    fieldnames = list(existing[0])
    known = {row["metadata_attribute_identifier"] for row in existing}
    added = []
    for row in csv.DictReader(SOURCE.open(encoding="utf-8")):
        identifier = row["attribute_id"]
        if identifier in known:
            continue
        added.append({
            "metadata_attribute_identifier": identifier,
            "silver_table": row["silver_table"],
            "silver_column": row["silver_column"],
            "source_contract": row["source_contract"],
            "source_payload_path": row["original_part_path"],
            "transformation_rule": row["transformation_rule"],
            "expected_value": row["expected_value"],
            "actual_value": row["actual_value"],
            "evidence_reference": row["evidence_reference"],
            "validation_method": row["independent_validation_method"],
            "validation_outcome": "independently_validated" if row["outcome"] == "pass" else "failed",
            "relevant_limitations": row["limitations"],
            "evidence_baseline": "kinfield-metadata-acquisition-1",
        })
    with TARGET.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(existing + added)
    print({"existing": len(existing), "added": len(added), "total": len(existing) + len(added)})


if __name__ == "__main__":
    main()
