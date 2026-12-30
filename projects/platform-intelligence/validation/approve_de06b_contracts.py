"""Record owner approval on Silver contracts without changing grains."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = ROOT / "config" / "contracts" / "silver"


def update(path: Path) -> None:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, dict):
        if "contract_status" in payload:
            payload["contract_status"] = "approved_de06b"
        if "approval_required" in payload:
            payload["approval_required"] = False
        if path.name == "implementation-phases.json":
            payload["phases"]["data_quality_issue"] = "DE-06B"
            payload["phase_corrections"] = [
                {
                    "table_name": "data_quality_issue",
                    "from_phase": "DE-06F",
                    "to_phase": "DE-06B",
                    "reason": "DE-06B requires reusable quality infrastructure and published quality records. Grain and columns are unchanged.",
                    "breaking": False,
                }
            ]
        if path.name == "table-catalog.json":
            for table in payload["tables"]:
                if table["table_name"] == "data_quality_issue":
                    table["implementation_phase"] = "DE-06B"
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    for path in sorted(CONTRACTS.glob("*.json")):
        update(path)
    readme = CONTRACTS / "README.md"
    readme.write_text(
        """# Approved Silver contracts

These files are the approved Silver v2 architecture contracts.

Status: `approved_de06b`. The project owner approved the DE-06A architecture before DE-06B implementation.

They are logical contracts. Physical Parquet, DuckDB, and CSV implementations must conform to them.

| File | Purpose |
| --- | --- |
| `table-catalog.json` | Approved tables, grains, phases, and classifications |
| `column-schemas.json` | Column-level logical and Arrow types |
| `entity-keys.json` | Primary, natural, parent, and foreign keys |
| `relationships.json` | Relationship endpoints |
| `source-mappings.json` | Source contracts per table |
| `source-authority.json` | Attribute-level authority rules |
| `metadata-acquisition-mapping.json` | Mapping of all 97 acquisition attributes |
| `completeness-rules.json` | Completeness statuses |
| `data-quality-rules.json` | Validation categories |
| `sensitivity-classifications.json` | Sensitivity classes and restricted tables |
| `implementation-phases.json` | Phase assignment per table |
| `gold-compatibility.json` | Legacy Silver to Silver v2 mappings |

Validate with:

```text
python -m platform_intelligence validate-silver-contracts
```

DE-06B implements the tables assigned to that phase. `data_quality_issue` was moved from DE-06F to DE-06B so quality records can be produced with the first Silver v2 runtime. Later-phase tables remain unimplemented.
""",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
