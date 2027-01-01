"""Execute Gold v2 exploration SQL against corrected historical output."""

from __future__ import annotations

import json
from pathlib import Path

from platform_intelligence.gold_v2.exploration import query

PROJECT = Path(__file__).resolve().parents[1]
TABLES = PROJECT / "runtime" / "de07b1-gold-v2" / "kinfield-evidence-4" / "gold-schema-0" / "current" / "tables"
SQL = PROJECT / "sample-data" / "gold" / "examples" / "exploration.sql"
OUT = PROJECT / "runtime" / "de07b1-sql-examples.json"


def statements(text: str) -> list[str]:
    chunks = []
    current = []
    for line in text.splitlines():
        if line.startswith("--"):
            continue
        current.append(line)
        if line.strip().endswith(";"):
            statement = "\n".join(current).strip()
            if statement:
                chunks.append(statement)
            current = []
    return chunks


def main() -> int:
    results = []
    failures = []
    for index, sql in enumerate(statements(SQL.read_text(encoding="utf-8")), start=1):
        try:
            rows = query(TABLES, sql)
            results.append({"id": index, "row_count": len(rows), "ok": True})
        except Exception as exc:
            failures.append({"id": index, "error": str(exc), "sql": sql})
            results.append({"id": index, "ok": False, "error": str(exc)})
    payload = {"ok": not failures, "executed": len(results), "failures": failures, "results": results}
    OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": payload["ok"], "executed": payload["executed"], "failure_count": len(failures)}, indent=2))
    return 0 if payload["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
