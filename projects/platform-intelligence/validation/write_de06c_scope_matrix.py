"""Write the DE-06C scope matrix from approved contracts and runtime counts."""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PHASES = json.loads((ROOT / "config/contracts/silver/implementation-phases.json").read_text(encoding="utf-8"))["phases"]
CATALOG = {item["table_name"]: item for item in json.loads((ROOT / "config/contracts/silver/table-catalog.json").read_text(encoding="utf-8"))["tables"]}
KEYS = json.loads((ROOT / "config/contracts/silver/entity-keys.json").read_text(encoding="utf-8"))["tables"]
MANIFEST = json.loads((ROOT / "runtime/silver-v2/kinfield-metadata-acquisition-1/silver-schema-0/current/manifest.json").read_text(encoding="utf-8"))
INDEX = {row["table_name"]: row for row in csv.DictReader((ROOT / "sample-data/silver/table-index.csv").open(encoding="utf-8"))}

FORMATS = {
    "report_structure": "PBIR, PBIR-Legacy",
    "model_structure": "TMDL, TMSL, Scanner",
    "quality": "all definition formats",
}


def main() -> None:
    rows = []
    for name, phase in PHASES.items():
        if phase != "DE-06C":
            continue
        catalog = CATALOG[name]
        parent = ",".join(KEYS[name].get("parent_keys") or [])
        published = INDEX.get(name, {})
        rows.append({
            "table_name": name,
            "domain": catalog["domain"],
            "grain": catalog["row_grain"],
            "primary_key": ",".join(catalog["primary_key"]),
            "parent_entity": parent,
            "historical_pattern": catalog["historical_behavior"],
            "source_dependencies": "fabric.report_definition, fabric.semantic_model_definition, powerbi.workspace_scanner",
            "native_format_applicability": FORMATS.get(catalog["domain"], "native definitions"),
            "sensitivity": catalog["sensitivity"],
            "publication_eligibility": published.get("publication_status") or "pending",
            "implementation_phase": phase,
            "validation_requirements": "independent grain, identity, parent, count, attribute, completeness, provenance",
            "runtime_row_count": (MANIFEST.get("tables") or {}).get(name, {}).get("row_count"),
            "published_row_count": published.get("published_sample_row_count"),
        })
    output = ROOT / "docs/engineering/de06c-evidence/scope-matrix.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({"tables": len(rows), "path": str(output)}))


if __name__ == "__main__":
    main()
