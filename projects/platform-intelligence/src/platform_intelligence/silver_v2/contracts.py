"""Load and validate approved Silver machine-readable contracts."""

from __future__ import annotations

import json
from pathlib import Path

import pyarrow as pa

ARROW_TYPES = {
    "utf8": pa.string(),
    "bool": pa.bool_(),
    "int32": pa.int32(),
    "int64": pa.int64(),
    "float64": pa.float64(),
    "date32": pa.date32(),
    "decimal128(18, 2)": pa.decimal128(18, 2),
    "timestamp[us, UTC]": pa.timestamp("us", tz="UTC"),
}


class ContractError(ValueError):
    pass


def contract_dir(project_root: Path) -> Path:
    return project_root / "config" / "contracts" / "silver"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_contracts(project_root: Path) -> dict:
    root = contract_dir(project_root)
    payload = {
        "catalog": load_json(root / "table-catalog.json"),
        "columns": load_json(root / "column-schemas.json"),
        "keys": load_json(root / "entity-keys.json"),
        "relationships": load_json(root / "relationships.json"),
        "phases": load_json(root / "implementation-phases.json"),
        "authority": load_json(root / "source-authority.json"),
        "mappings": load_json(root / "source-mappings.json"),
        "sensitivity": load_json(root / "sensitivity-classifications.json"),
        "completeness": load_json(root / "completeness-rules.json"),
        "quality": load_json(root / "data-quality-rules.json"),
        "acquisition": load_json(root / "metadata-acquisition-mapping.json"),
        "gold": load_json(root / "gold-compatibility.json"),
    }
    validate_contracts(payload)
    return payload


def implemented_tables(contracts: dict, phase: str | tuple[str, ...] | list[str] = "DE-06B") -> list[str]:
    phases = {phase} if isinstance(phase, str) else set(phase)
    return sorted(name for name, assigned in contracts["phases"]["phases"].items() if assigned in phases)


def arrow_schema(contracts: dict, table_name: str) -> pa.Schema:
    fields = []
    for column in contracts["columns"]["tables"][table_name]:
        arrow = ARROW_TYPES.get(column["arrow_type"])
        if arrow is None:
            raise ContractError(f"Unsupported Arrow type {column['arrow_type']} on {table_name}.{column['name']}")
        fields.append(pa.field(column["name"], arrow, nullable=column["nullable"]))
    return pa.schema(fields)


def validate_contracts(contracts: dict) -> None:
    tables = {item["table_name"] for item in contracts["catalog"]["tables"]}
    if tables != set(contracts["columns"]["tables"]):
        raise ContractError("Catalog and column schemas do not list the same tables.")
    if tables != set(contracts["phases"]["phases"]):
        raise ContractError("Catalog and implementation phases do not list the same tables.")
    for name in tables:
        columns = [item["name"] for item in contracts["columns"]["tables"][name]]
        if len(columns) != len(set(columns)):
            raise ContractError(f"Duplicate columns in {name}")
        for key in contracts["keys"]["tables"][name]["primary_key"]:
            if key not in columns:
                raise ContractError(f"Missing primary key {name}.{key}")
        arrow_schema(contracts, name)


def validate_rows(contracts: dict, table_name: str, rows: list[dict]) -> list[str]:
    failures = []
    columns = contracts["columns"]["tables"][table_name]
    names = [item["name"] for item in columns]
    required = [item["name"] for item in columns if not item["nullable"]]
    keys = contracts["keys"]["tables"][table_name]["primary_key"]
    seen = set()
    for index, row in enumerate(rows):
        extra = set(row) - set(names)
        if extra:
            failures.append(f"{table_name}[{index}] unexpected columns {sorted(extra)}")
        for name in required:
            if row.get(name) is None:
                failures.append(f"{table_name}[{index}] missing required {name}")
        identity = tuple(row.get(key) for key in keys)
        if identity in seen:
            failures.append(f"{table_name} duplicate primary key {identity}")
        seen.add(identity)
    return failures
