"""Update DE-06B mapping statuses for attributes actually standardized."""

from __future__ import annotations

import json
from pathlib import Path

IMPLEMENTED_TABLES = {
    "tenant",
    "capacity",
    "capacity_observation",
    "workspace",
    "workspace_observation",
    "artifact",
    "artifact_observation",
    "directory_principal",
    "directory_principal_observation",
    "group_membership_observation",
    "unresolved_principal",
    "workspace_role_assignment",
    "artifact_permission_assignment",
    "report",
    "report_observation",
    "semantic_model",
    "semantic_model_observation",
}
VALIDATED_ATTRIBUTES = {
    "tenant.capacity.id",
    "workspace.id",
    "report.id",
    "semantic_model.id",
    "directory.user.id",
    "workspace.access.role",
}


def main() -> int:
    project = Path(__file__).resolve().parents[1]
    path = project / "config" / "contracts" / "silver" / "metadata-acquisition-mapping.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    implemented = 0
    validated = 0
    designed = 0
    for row in payload["mappings"]:
        if (
            row.get("implementation_phase") == "DE-06B"
            and row.get("proposed_table") in IMPLEMENTED_TABLES
            and row.get("standardization_status") == "standardization_designed"
        ):
            if row["attribute_id"] in VALIDATED_ATTRIBUTES:
                row["standardization_status"] = "standardization_independently_validated"
                validated += 1
            else:
                row["standardization_status"] = "standardization_implemented"
            implemented += 1
        elif row.get("standardization_status") == "standardization_designed":
            designed += 1
    payload["standardization_implemented"] = implemented
    payload["standardization_independently_validated"] = validated
    payload["standardization_designed_remaining"] = designed
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"implemented": implemented, "validated": validated, "designed_remaining": designed}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
