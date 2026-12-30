"""Generate selected DE-06A markdown inventories from proposed contracts."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = ROOT / "config" / "contracts" / "silver"
DOCS = ROOT / "docs" / "engineering"


def load(name: str):
    return json.loads((CONTRACTS / name).read_text(encoding="utf-8"))


def write_catalog() -> None:
    catalog = load("table-catalog.json")
    keys = load("entity-keys.json")
    lines = [
        "# Silver table catalog",
        "",
        "Status: proposed DE-06A design. Owner approval is required before implementation.",
        "",
        "Machine-readable catalog: `config/contracts/silver/table-catalog.json`.",
        "",
        f"Proposed table count: {len(catalog['tables'])}.",
        "",
        "| Table | Domain | Grain | Primary key | Historical pattern | Phase | Classification |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for item in catalog["tables"]:
        pk = ", ".join(keys["tables"][item["table_name"]]["primary_key"])
        lines.append(
            f"| `{item['table_name']}` | {item['domain']} | {item['row_grain']} | `{pk}` | {item['historical_behavior']} | {item['implementation_phase']} | {item['classification']} |"
        )
    counts = Counter(item["domain"] for item in catalog["tables"])
    lines.extend(["", "## Counts by domain", ""])
    for domain, count in sorted(counts.items()):
        lines.append(f"- {domain}: {count}")
    lines.extend(
        [
            "",
            "## Publication",
            "",
            "Every proposed table has a publication disposition of related-key CSV after the implementing phase produces actual transformed rows. DE-06A publishes contracts only.",
            "",
        ]
    )
    (DOCS / "silver-table-catalog.md").write_text("\n".join(lines), encoding="utf-8")


def write_contracts() -> None:
    catalog = load("table-catalog.json")
    columns = load("column-schemas.json")
    keys = load("entity-keys.json")
    lines = [
        "# Silver data contracts",
        "",
        "Status: proposed DE-06A design. These contracts are independent of Parquet, DuckDB, and CSV implementations.",
        "",
        "Naming conventions: snake_case, explicit identifier suffixes, UTC timestamps, boolean names that state the condition, and no ambiguous names such as `date`, `status`, `value`, `type`, or `id` when a more specific name is required.",
        "",
        "Unknown values remain null. Companion availability or resolution fields are used where null alone is insufficient.",
        "",
        "Machine-readable schemas: `config/contracts/silver/column-schemas.json`.",
        "",
    ]
    for item in catalog["tables"]:
        name = item["table_name"]
        lines.extend(
            [
                f"## `{name}`",
                "",
                f"- Domain: {item['domain']}",
                f"- Grain: {item['row_grain']}",
                f"- Primary key: `{', '.join(keys['tables'][name]['primary_key'])}`",
                f"- Historical behavior: {item['historical_behavior']}",
                f"- Sensitivity: {item['sensitivity']}",
                f"- Phase: {item['implementation_phase']}",
                "",
                "| Column | Logical type | Arrow type | Nullable | Meaning | Sensitivity |",
                "| --- | --- | --- | --- | --- | --- |",
            ]
        )
        for col in columns["tables"][name]:
            lines.append(
                f"| `{col['name']}` | {col['logical_type']} | {col['arrow_type']} | {str(col['nullable']).lower()} | {col['meaning']} | {col['sensitivity']} |"
            )
        lines.append("")
    (DOCS / "silver-data-contracts.md").write_text("\n".join(lines), encoding="utf-8")


def write_mapping() -> None:
    mapping = load("metadata-acquisition-mapping.json")
    lines = [
        "# Metadata acquisition to Silver mapping",
        "",
        "Acquisition coverage remains 84 of 97. Silver design coverage is not acquisition coverage.",
        "",
        "Standardization implemented: none in DE-06A.",
        "",
        "| Attribute | Acquisition status | Source | Proposed table | Proposed column | Standardization status | Phase |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for item in mapping["mappings"]:
        lines.append(
            f"| `{item['attribute_id']}` | {item['acquisition_status']} | `{item['available_source']}` | `{item['proposed_table']}` | `{item['proposed_column']}` | {item['standardization_status']} | {item['implementation_phase']} |"
        )
    designed = sum(1 for item in mapping["mappings"] if item["standardization_status"] == "standardization_designed")
    deferred = sum(1 for item in mapping["mappings"] if item["standardization_status"] == "deferred")
    excluded = sum(1 for item in mapping["mappings"] if item["standardization_status"] == "excluded")
    lines.extend(
        [
            "",
            f"- Standardization designed: {designed}",
            f"- Deferred: {deferred}",
            f"- Excluded: {excluded}",
            "- Standardization implemented: 0",
            "- Standardization validated: 0",
            "",
        ]
    )
    (DOCS / "silver-metadata-acquisition-mapping.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    write_catalog()
    write_contracts()
    write_mapping()
    print("generated catalog, contracts, and mapping docs")


if __name__ == "__main__":
    main()
