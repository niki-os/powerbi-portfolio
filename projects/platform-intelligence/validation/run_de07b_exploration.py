"""Execute Gold v2 exploration SQL and record results."""

from __future__ import annotations

import json
import time
from pathlib import Path

from platform_intelligence.gold_v2.exploration import query

PROJECT = Path(__file__).resolve().parents[1]
TABLES = PROJECT / "runtime" / "de07b-gold-v2" / "kinfield-evidence-4" / "gold-schema-0" / "current" / "tables"
SQL_PATH = PROJECT / "sample-data" / "gold" / "examples" / "exploration.sql"


def statements(text: str) -> list[tuple[str, str]]:
    blocks = []
    current_title = "untitled"
    current = []
    for line in text.splitlines():
        if line.startswith("-- ") and line[3:4].isdigit():
            if current:
                sql = "\n".join(current).strip()
                if sql:
                    blocks.append((current_title, sql))
            current_title = line[3:].strip()
            current = []
        elif line.startswith("--"):
            continue
        else:
            current.append(line)
    if current:
        sql = "\n".join(current).strip()
        if sql:
            blocks.append((current_title, sql))
    return blocks


def main() -> int:
    results = []
    for title, sql in statements(SQL_PATH.read_text(encoding="utf-8")):
        started = time.perf_counter()
        try:
            rows = query(TABLES, sql)
            status = "executed"
            error = None
        except Exception as exc:
            rows = []
            status = "failed"
            error = str(exc)
        results.append(
            {
                "title": title,
                "status": status,
                "elapsed_seconds": round(time.perf_counter() - started, 3),
                "row_count": len(rows),
                "preview": rows[:8],
                "error": error,
            }
        )
        print(json.dumps({"title": title, "status": status, "row_count": len(rows), "error": error}))
    payload = {"ok": all(item["status"] == "executed" for item in results), "queries": results}
    destination = PROJECT / "runtime" / "de07b-exploration-results.json"
    destination.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")
    return 0 if payload["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
