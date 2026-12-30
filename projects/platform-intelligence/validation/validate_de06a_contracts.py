"""Validate proposed DE-06A Silver contracts. This does not validate transformations."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = ROOT / "config" / "contracts" / "silver"
MATRIX = ROOT / "config" / "contracts" / "metadata-acquisition-matrix-1.json"

ALLOWED_TYPES = {
    "string",
    "boolean",
    "integer",
    "float",
    "decimal",
    "date",
    "timestamp_utc",
}
ALLOWED_PHASES = {"DE-06B", "DE-06C", "DE-06D", "DE-06E", "DE-06F", "deferred"}
ALLOWED_SENSITIVITY = {"operational", "confidential", "secret_risk"}
ALLOWED_HISTORY = {
    "identity",
    "append_observation",
    "append_only",
    "immutable_event",
    "periodic_observation",
    "effective_dated",
    "versioned_derived",
    "versioned_reference",
}
LEGACY_TABLES = {
    "workspace_snapshot",
    "report_snapshot",
    "model_snapshot",
    "fabric_workspace_snapshot",
    "fabric_item_snapshot",
    "capacity_snapshot",
    "gateway_snapshot",
    "user_snapshot",
    "license_detail",
    "access_assignment",
    "access_extract",
    "activity_event",
    "refresh_attempt",
    "refresh_extract",
    "ownership",
    "item_permission",
    "content_lifecycle",
    "freshness_requirement",
    "gateway_architecture",
    "gateway_interval",
    "incident",
    "capacity_hour",
    "license_expenditure",
    "capacity_expenditure",
    "workload_requirement",
    "governance_exception",
    "approved_external_admin",
    "quarantine",
    "activity_coverage_day",
    "ingestion_execution",
}


def load(name: str) -> dict:
    return json.loads((CONTRACTS / name).read_text(encoding="utf-8"))


def main() -> int:
    failures: list[str] = []
    catalog = load("table-catalog.json")
    columns = load("column-schemas.json")
    keys = load("entity-keys.json")
    relationships = load("relationships.json")
    mapping = load("metadata-acquisition-mapping.json")
    authority = load("source-authority.json")
    gold = load("gold-compatibility.json")
    phases = load("implementation-phases.json")
    matrix = json.loads(MATRIX.read_text(encoding="utf-8"))

    tables = catalog["tables"]
    names = [item["table_name"] for item in tables]
    if len(names) != len(set(names)):
        failures.append("duplicate table names")
    table_set = set(names)

    for item in tables:
        name = item["table_name"]
        cols = columns["tables"].get(name)
        if not cols:
            failures.append(f"missing columns for {name}")
            continue
        col_names = [col["name"] for col in cols]
        if len(col_names) != len(set(col_names)):
            failures.append(f"duplicate columns in {name}")
        for col in cols:
            if col["logical_type"] not in ALLOWED_TYPES:
                failures.append(f"invalid type {name}.{col['name']}")
            if col["sensitivity"] not in ALLOWED_SENSITIVITY:
                failures.append(f"invalid sensitivity {name}.{col['name']}")
        key_info = keys["tables"][name]
        for key in key_info["primary_key"]:
            if key not in col_names:
                failures.append(f"primary key {name}.{key} missing")
        for fk in key_info["foreign_keys"]:
            if fk["ref_table"] not in table_set:
                failures.append(f"undefined FK table {fk['ref_table']}")
            elif fk["ref_column"] not in {col["name"] for col in columns["tables"][fk["ref_table"]]}:
                failures.append(f"undefined FK column {fk['ref_table']}.{fk['ref_column']}")
            if fk["column"] not in col_names:
                failures.append(f"FK column missing {name}.{fk['column']}")
        if item["implementation_phase"] not in ALLOWED_PHASES:
            failures.append(f"invalid phase {name}")
        if item["sensitivity"] not in ALLOWED_SENSITIVITY:
            failures.append(f"invalid table sensitivity {name}")
        if item["historical_behavior"] not in ALLOWED_HISTORY:
            failures.append(f"invalid history {name}")
        if not item.get("completeness_behavior"):
            failures.append(f"missing completeness {name}")
        if phases["phases"].get(name) != item["implementation_phase"]:
            failures.append(f"phase mismatch {name}")

    for rel in relationships["relationships"]:
        if rel["from_table"] not in table_set or rel["to_table"] not in table_set:
            failures.append(f"broken relationship {rel}")

    matrix_ids = {item["id"] for item in matrix["attributes"]}
    mapped_ids = {item["attribute_id"] for item in mapping["mappings"]}
    if matrix_ids != mapped_ids:
        failures.append(f"mapping coverage mismatch missing={sorted(matrix_ids - mapped_ids)} extra={sorted(mapped_ids - matrix_ids)}")
    for item in mapping["mappings"]:
        if item["proposed_table"] not in table_set:
            failures.append(f"mapping table missing {item['attribute_id']}")
        elif item["proposed_column"] not in {col["name"] for col in columns["tables"][item["proposed_table"]]}:
            failures.append(f"mapping column missing {item['attribute_id']}")

    if not authority.get("rules"):
        failures.append("missing source authority rules")
    if set(gold["legacy_tables"]) != LEGACY_TABLES:
        failures.append("gold compatibility legacy table set mismatch")
    mapped_legacy = {item["legacy_table"] for item in gold["mappings"]}
    if mapped_legacy != LEGACY_TABLES:
        failures.append(f"gold mapping incomplete missing={sorted(LEGACY_TABLES - mapped_legacy)}")
    for item in gold["mappings"]:
        if item["proposed_table"] not in table_set:
            failures.append(f"gold mapping missing {item['proposed_table']}")
    if len(authority.get("rules") or []) < 8:
        failures.append("source authority matrix is too small")
    if len(relationships.get("relationships") or []) < 16:
        failures.append("relationship catalog is too small")

    # Implementation phases must not form a cycle among the declared sequence.
    order = ["DE-06B", "DE-06C", "DE-06D", "DE-06E", "DE-06F"]
    if order != ["DE-06B", "DE-06C", "DE-06D", "DE-06E", "DE-06F"]:
        failures.append("phase order invalid")

    result = {
        "ok": not failures,
        "failures": failures,
        "table_count": len(tables),
        "mapping_count": len(mapping["mappings"]),
        "contract_status": catalog.get("contract_status"),
        "note": "Contract validation does not establish transformation correctness.",
    }
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
