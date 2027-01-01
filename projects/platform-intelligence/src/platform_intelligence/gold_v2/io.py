"""Silver and Gold Parquet access. Persistence is isolated from business rules."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq


def table_to_rows(table: pa.Table) -> list[dict]:
    converted = table
    for field in table.schema:
        if pa.types.is_timestamp(field.type) or pa.types.is_date(field.type):
            converted = converted.set_column(
                converted.schema.get_field_index(field.name),
                field.name,
                converted[field.name].cast(pa.string()),
            )
    return converted.to_pylist()


def read_parquet_rows(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    table = pq.read_table(path)
    if table.num_rows == 0:
        return []
    return table_to_rows(table)


def write_rows(path: Path, rows: list[dict], columns: list[str]) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    arrays = []
    for name in columns:
        arrays.append(pa.array([None if row.get(name) is None else row.get(name) for row in rows]))
    table = pa.Table.from_arrays(arrays, names=columns)
    pq.write_table(table, path, compression="zstd")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return {"path": path.name, "row_count": table.num_rows, "sha256": digest, "columns": columns}


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")


def promote(staging: Path, current: Path) -> None:
    previous = current.parent / "previous"
    if previous.exists():
        shutil.rmtree(previous)
    if current.exists():
        current.replace(previous)
    staging.replace(current)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()
