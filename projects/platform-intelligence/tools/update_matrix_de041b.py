"""Preserve the DE-04.1A matrix baseline and record DE-04.1B scanner coverage."""

from __future__ import annotations

import json
import shutil
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "config" / "contracts" / "metadata-acquisition-matrix-1.json"
BASELINE = ROOT / "config" / "contracts" / "metadata-acquisition-matrix-1-research-baseline.json"

IMPLEMENTED = {
    "report.user.access_right",
    "semantic_model.schema_retrieval_error",
    "table.name",
    "table.is_hidden",
    "table.source_expression",
    "table.description",
    "column.name",
    "column.data_type",
    "column.is_hidden",
    "column.format_string",
    "measure.name",
    "measure.expression",
    "measure.description",
    "measure.format_string",
    "measure.is_hidden",
    "semantic_model.shared_expression",
    "semantic_model.role.name",
    "data_source.connection_details",
    "data_source.gateway_id",
    "dependency.upstream_dataflow",
    "dependency.upstream_dataset",
    "semantic_model.schema_may_not_be_up_to_date",
}


def main() -> None:
    if not BASELINE.exists():
        shutil.copyfile(SOURCE, BASELINE)
    payload = json.loads(BASELINE.read_text(encoding="utf-8"))
    before = Counter(item["current_extractor_coverage"] for item in payload["attributes"])
    updated = []
    for item in payload["attributes"]:
        row = dict(item)
        if row["id"] in IMPLEMENTED:
            row["current_catalog_coverage"] = "implemented"
            row["current_extractor_coverage"] = "acquired_if_returned"
            row["current_simulator_coverage"] = "realistic"
            row["current_bronze_preservation_coverage"] = "preserved_if_returned"
            row["recommended_future_implementation_phase"] = "already_implemented"
            row["known_coverage_limitations"] = (
                row.get("known_coverage_limitations", "")
                + " DE-04.1B requests the documented scanner flag, preserves the raw property when returned, and validates fictional simulator behavior. Live tenant validation and Silver standardization remain outstanding."
            ).strip()
        elif row["id"] == "relationship.definition":
            row["current_catalog_coverage"] = "implemented"
            row["current_extractor_coverage"] = "acquired_if_returned"
            row["current_simulator_coverage"] = "partial"
            row["current_bronze_preservation_coverage"] = "preserved_if_returned"
            row["known_coverage_limitations"] = (
                "Relationship objects remain undocumented in the Scanner Relationship definition. DE-04.1B preserves returned relationship properties without claiming a supported schema."
            )
        updated.append(row)
    payload["attributes"] = updated
    SOURCE.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    after = Counter(item["current_extractor_coverage"] for item in updated)
    print(json.dumps({"before": before, "after": after, "attributes": len(updated)}, default=dict))


if __name__ == "__main__":
    main()
