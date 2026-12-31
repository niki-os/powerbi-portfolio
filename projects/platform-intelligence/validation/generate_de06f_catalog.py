"""Generate the final Silver catalog markdown from approved contracts and runtime counts."""

from __future__ import annotations

import json
from pathlib import Path

import pyarrow.parquet as pq

from platform_intelligence.silver_v2.contracts import load_contracts

ROOT = Path(__file__).resolve().parents[1]
HIST = ROOT / "runtime" / "de06f-historical-silver" / "kinfield-evidence-4" / "silver-schema-0" / "current"
META = ROOT / "runtime" / "de06f-metadata-silver" / "kinfield-metadata-acquisition-1" / "silver-schema-0" / "current"
RESTRICTED = {"model_expression", "model_data_source", "semantic_model_definition_observation"}


def count(current: Path, name: str) -> int:
    for folder in ("tables", "restricted"):
        path = current / folder / f"{name}.parquet"
        if path.is_file():
            return pq.read_table(path).num_rows
    return 0


def main() -> None:
    contracts = load_contracts(ROOT)
    tables = contracts["catalog"]["tables"]
    lines = [
        "# Silver final table catalog",
        "",
        "This is the authoritative DE-06F Silver catalog. The original 85-table catalog was a design baseline.",
        "",
        f"- Original catalog count: 85",
        f"- Final approved catalog count: {len(tables)}",
        "- Added tables: `observation_temporal_evidence`, `incident_observation`, `license_service_plan`, `principal_service_plan_observation`",
        "- Removed or superseded tables: none. The timing sidecar remains a compatibility copy only.",
        "- Extended schemas: capacity telemetry, report-model bindings, gateway intervals, license SKU and assignment, incident identity, legacy compatibility map",
        "",
        "| Table | Domain | Grain | Primary key | Historical pattern | Historical rows | Metadata rows | Publication |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for item in tables:
        name = item["table_name"]
        publication = "restricted_not_published" if name in RESTRICTED else "published_or_sampled"
        lines.append(
            f"| `{name}` | {item['domain']} | {item['row_grain']} | {', '.join(item['primary_key'])} | {item.get('historical_behavior')} | {count(HIST, name)} | {count(META, name)} | {publication} |"
        )
    lines.extend([
        "",
        "## Column contracts",
        "",
        "Machine-readable column definitions, types, units, and null semantics are in `config/contracts/silver/column-schemas.json`.",
        "Keys and relationships are in `entity-keys.json` and `relationships.json`.",
        "",
        "## Known limitations",
        "",
        "- Historical replay does not include report or semantic-model definition acquisition.",
        "- Unattended `graph.license_details` remains unsupported. Historical replay evidence is standardized as legacy compatibility.",
        "- Metadata and historical subscribed SKU payloads do not include service plans. Integration fixtures do.",
        "- CU-seconds are preserved only when the source supplies them.",
        "- Restricted expressions remain unpublished.",
    ])
    out = ROOT / "docs" / "engineering" / "silver-final-table-catalog.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"tables": len(tables), "path": str(out)}))


if __name__ == "__main__":
    main()
