"""DuckDB exploration against Gold v2 Parquet output."""

from __future__ import annotations

from pathlib import Path

import duckdb


def connect(table_dir: Path):
    connection = duckdb.connect(database=":memory:")
    try:
        connection.execute("SET TimeZone='UTC'")
    except Exception:
        pass
    for path in sorted(table_dir.glob("*.parquet")):
        posix = path.as_posix()
        try:
            connection.execute(f"CREATE VIEW {path.stem} AS SELECT * FROM read_parquet('{posix}')")
        except Exception:
            connection.execute(
                f"CREATE VIEW {path.stem} AS SELECT * FROM read_parquet('{posix}')"
            )
    return connection


def query(table_dir: Path, sql: str) -> list[dict]:
    connection = connect(table_dir)
    result = connection.execute(sql)
    columns = [item[0] for item in result.description]
    rows = []
    for values in result.fetchall():
        rows.append({columns[index]: values[index] for index in range(len(columns))})
    return rows
