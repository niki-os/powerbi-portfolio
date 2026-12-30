"""Execute DE-06B SQL examples and record actual results."""

from __future__ import annotations

import json
from pathlib import Path

import duckdb

from platform_intelligence.silver_v2.exploration import connect
from platform_intelligence.silver_v2.storage import table_to_rows

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "runtime" / "silver-v2" / "kinfield-metadata-acquisition-1" / "silver-schema-0" / "current" / "tables"
EXAMPLES = ROOT / "sample-data" / "silver" / "examples" / "exploration.sql"
SAMPLE = ROOT / "sample-data" / "silver"


def statements(path: Path) -> list[tuple[str, str]]:
    chunks = []
    current_name = None
    current = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("-- Example"):
            if current_name and current:
                chunks.append((current_name, "\n".join(current)))
            current_name = line[3:].strip()
            current = []
            continue
        if line.startswith("--"):
            continue
        current.append(line)
    if current_name and current:
        chunks.append((current_name, "\n".join(current)))
    return chunks


def main() -> None:
    connection = connect(TABLES)
    results = {}
    for name, sql in statements(EXAMPLES):
        sql = sql.strip()
        if not sql:
            continue
        results[name] = table_to_rows(connection.sql(sql).to_arrow_table())
    sample = duckdb.connect(database=":memory:")
    sample.execute(f"SET FILE_SEARCH_PATH='{SAMPLE.as_posix()}'")
    sample_sql = (SAMPLE / "examples" / "sample-joins.sql").read_text(encoding="utf-8")
    sample_results = []
    for statement in [item.strip() for item in sample_sql.split(";") if item.strip() and not item.strip().startswith("--")]:
        cleaned = "\n".join(line for line in statement.splitlines() if not line.startswith("--"))
        if cleaned.strip():
            sample_results.append(table_to_rows(sample.sql(cleaned).to_arrow_table()))
    results["Example L"] = sample_results
    output = ROOT / "docs" / "engineering" / "de06b-evidence" / "sql-results.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(results, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps({key: len(value) if isinstance(value, list) else value for key, value in results.items()}, indent=2))


if __name__ == "__main__":
    main()
