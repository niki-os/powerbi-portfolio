"""Sync mapping markdown statuses from the machine-readable mapping."""

from __future__ import annotations

import json
from pathlib import Path


def main() -> int:
    project = Path(__file__).resolve().parents[1]
    mapping = json.loads((project / "config" / "contracts" / "silver" / "metadata-acquisition-mapping.json").read_text(encoding="utf-8"))
    implemented = 0
    validated = 0
    designed = 0
    deferred = 0
    excluded = 0
    rows = [
        "# Metadata acquisition to Silver mapping",
        "",
        "Acquisition coverage remains 84 of 97. Silver design coverage is not acquisition coverage.",
        "",
        "DE-06B implemented inventory, identity, and access attributes. Structural parsing remains unimplemented.",
        "",
        "| Attribute | Acquisition status | Source | Proposed table | Proposed column | Standardization status | Phase |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in mapping["mappings"]:
        status = row["standardization_status"]
        if status == "standardization_independently_validated":
            validated += 1
            implemented += 1
        elif status == "standardization_implemented":
            implemented += 1
        elif status == "standardization_designed":
            designed += 1
        elif status == "deferred":
            deferred += 1
        elif status == "excluded":
            excluded += 1
        rows.append(
            "| `{attribute_id}` | {acquisition_status} | `{available_source}` | `{proposed_table}` | `{proposed_column}` | {standardization_status} | {implementation_phase} |".format(
                **row
            )
        )
    rows.extend(
        [
            "",
            f"- Standardization designed remaining: {designed}",
            f"- Deferred: {deferred}",
            f"- Excluded: {excluded}",
            f"- Standardization implemented: {implemented}",
            f"- Standardization independently validated: {validated}",
            "",
        ]
    )
    path = project / "docs" / "engineering" / "silver-metadata-acquisition-mapping.md"
    path.write_text("\n".join(rows), encoding="utf-8")
    print(json.dumps({"implemented": implemented, "validated": validated, "designed": designed}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
