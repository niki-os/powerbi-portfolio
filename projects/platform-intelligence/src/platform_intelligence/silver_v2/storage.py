"""Parquet persistence for Silver v2."""

from __future__ import annotations

import hashlib
import json
import shutil
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from platform_intelligence.silver_v2.contracts import arrow_schema


def parse_timestamp(value):
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    text = str(value).replace("Z", "+00:00")
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def rows_to_table(contracts: dict, table_name: str, rows: list[dict]) -> pa.Table:
    schema = arrow_schema(contracts, table_name)
    columns = []
    for field in schema:
        values = []
        for row in rows:
            value = row.get(field.name)
            if pa.types.is_timestamp(field.type):
                value = parse_timestamp(value)
            elif pa.types.is_date32(field.type) and value not in {None, ""}:
                value = value if isinstance(value, date) and not isinstance(value, datetime) else date.fromisoformat(str(value)[:10])
            elif pa.types.is_decimal(field.type) and value not in {None, ""}:
                value = value if isinstance(value, Decimal) else Decimal(str(value))
            values.append(value)
        columns.append(pa.array(values, type=field.type))
    return pa.Table.from_arrays(columns, schema=schema)


def write_tables(contracts: dict, tables: dict[str, list[dict]], destination: Path, implemented: list[str]) -> dict:
    destination.mkdir(parents=True, exist_ok=True)
    manifests = {}
    for name in implemented:
        table = rows_to_table(contracts, name, tables.get(name, []))
        path = destination / f"{name}.parquet"
        pq.write_table(table, path, compression="zstd")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        manifests[name] = {"path": path.name, "row_count": table.num_rows, "sha256": digest, "columns": table.column_names}
    return manifests


def promote(staging: Path, current: Path) -> None:
    previous = current.parent / "previous"
    if previous.exists():
        shutil.rmtree(previous)
    if current.exists():
        current.replace(previous)
    staging.replace(current)


def write_observation_timing(path: Path, observations: list[dict]) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for item in observations:
        observation = item.get("observation") or item
        timing = observation.get("timing") or {}
        rows.append(
            {
                "source_observation_id": observation.get("observation_id"),
                "source_observation_time": parse_timestamp(timing.get("source_observation_time")),
                "evidence_availability_at": parse_timestamp(timing.get("evidence_availability_time")),
                "acquired_at": parse_timestamp(timing.get("acquisition_completion_time") or timing.get("acquired_at")),
            }
        )
    table = pa.Table.from_pylist(
        rows,
        schema=pa.schema(
            [
                ("source_observation_id", pa.string()),
                ("source_observation_time", pa.timestamp("us", tz="UTC")),
                ("evidence_availability_at", pa.timestamp("us", tz="UTC")),
                ("acquired_at", pa.timestamp("us", tz="UTC")),
            ]
        ),
    )
    pq.write_table(table, path, compression="zstd")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return {
        "path": "timing/observation_timing.parquet",
        "timing_version": "silver-timing-2",
        "authoritative_table": "observation_temporal_evidence",
        "row_count": table.num_rows,
        "sha256": digest,
        "columns": table.column_names,
        "durable": True,
        "source": "BronzeEvidenceReader observation timing",
    }


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")


def table_to_rows(table: pa.Table) -> list[dict]:
    converted = table
    for field in table.schema:
        if pa.types.is_timestamp(field.type):
            converted = converted.set_column(
                converted.schema.get_field_index(field.name),
                field.name,
                converted[field.name].cast(pa.string()),
            )
    columns = converted.column_names
    values = [converted[name].to_pylist() for name in columns]
    rows = []
    for index in range(converted.num_rows):
        rows.append({name: values[col][index] for col, name in enumerate(columns)})
    return rows
