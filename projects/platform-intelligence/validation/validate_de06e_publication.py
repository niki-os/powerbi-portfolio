"""Validate DE-06E Silver publication correspondence."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pyarrow.parquet as pq

from platform_intelligence.silver_v2.storage import table_to_rows
from validate_de06e import DE06E_TABLES

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    index = list(csv.DictReader((ROOT / "sample-data" / "silver" / "table-index.csv").open(encoding="utf-8")))
    by_name = {row["table_name"]: row for row in index}
    runtime = ROOT / "runtime" / "silver-v2" / "kinfield-metadata-acquisition-1" / "silver-schema-0" / "current" / "tables"
    failures = []
    published = {}
    for name in DE06E_TABLES:
        row = by_name.get(name)
        if row is None:
            failures.append(f"missing index row {name}")
            continue
        parquet = runtime / f"{name}.parquet"
        runtime_count = pq.read_table(parquet).num_rows if parquet.is_file() else None
        if row["publication_status"] == "restricted_not_published":
            published[name] = {"status": row["publication_status"]}
            continue
        csv_path = ROOT / "sample-data" / "silver" / row["csv_path"]
        if not csv_path.is_file():
            failures.append(f"missing csv {name}")
            continue
        sample_count = sum(1 for _ in csv.DictReader(csv_path.open(encoding="utf-8")))
        if runtime_count != sample_count:
            failures.append(f"{name} runtime {runtime_count} published {sample_count}")
        published[name] = {"runtime": runtime_count, "published": sample_count, "csv": row["csv_path"]}
    result = {"ok": not failures, "failures": failures, "tables": published}
    output = ROOT / "docs" / "engineering" / "de06e-evidence" / "publication-validation.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
