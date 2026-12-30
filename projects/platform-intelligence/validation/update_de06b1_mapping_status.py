"""Record independent validation status for implemented DE-06B metadata attributes."""

from __future__ import annotations

import json
from pathlib import Path

IMPLEMENTED = {
    "tenant.capacity.id",
    "workspace.id",
    "workspace.name",
    "workspace.type",
    "workspace.state",
    "workspace.capacity_id",
    "workspace.description",
    "workspace.domain_id",
    "workspace.access.role",
    "report.id",
    "report.name",
    "report.dataset_id",
    "report.created_datetime",
    "report.modified_by",
    "report.dataset_workspace_id",
    "report.format",
    "report.endorsement",
    "report.user.access_right",
    "semantic_model.id",
    "semantic_model.name",
    "semantic_model.configured_by",
    "semantic_model.target_storage_mode",
    "semantic_model.schema_retrieval_error",
    "tenant.capacity.sku",
    "workspace.is_on_dedicated_capacity",
    "workspace.tags",
    "report.report_type",
    "report.sensitivity_label",
    "report.created_by",
    "semantic_model.description",
    "semantic_model.schema_may_not_be_up_to_date",
    "fabric_artifact.item.id",
    "dataflow.id",
    "fabric_artifact.lakehouse.inventory",
    "directory.user.id",
}


def main() -> int:
    path = Path("config/contracts/silver/metadata-acquisition-mapping.json")
    payload = json.loads(path.read_text(encoding="utf-8"))
    updated = 0
    for item in payload["mappings"]:
        if item["attribute_id"] in IMPLEMENTED:
            item["standardization_status"] = "standardization_independently_validated"
            updated += 1
    payload["standardization_implemented"] = 35
    payload["standardization_independently_validated"] = updated
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"updated": updated}))
    return 0 if updated == 35 else 1


if __name__ == "__main__":
    raise SystemExit(main())
