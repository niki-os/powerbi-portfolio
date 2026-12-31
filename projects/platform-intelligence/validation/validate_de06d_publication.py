"""Validate DE-06D repository publication against runtime Parquet."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pyarrow.parquet as pq

from platform_intelligence.silver_v2.publication import RESTRICTED_TABLES, publish_samples
from platform_intelligence.silver_v2.storage import table_to_rows
from validate_de06d import DE06D_TABLES

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    current = ROOT / "runtime" / "silver-v2" / "kinfield-metadata-acquisition-1" / "silver-schema-0" / "current"
    destination = ROOT / "sample-data" / "silver"
    manifest = json.loads((current / "manifest.json").read_text(encoding="utf-8"))
    published = publish_samples(ROOT, current / "tables", destination, manifest)
    failures = []
    index = list(csv.DictReader((destination / "table-index.csv").open(encoding="utf-8")))
    indexed = {row["table_name"]: row for row in index}
    for name in DE06D_TABLES:
        runtime_rows = table_to_rows(pq.read_table(current / "tables" / f"{name}.parquet"))
        csv_path = destination / indexed[name]["csv_path"]
        published_rows = list(csv.DictReader(csv_path.open(encoding="utf-8")))
        if len(published_rows) != len(runtime_rows):
            failures.append(f"{name} row count {len(published_rows)} != {len(runtime_rows)}")
        if name not in published["tables"]:
            failures.append(f"{name} missing from sample manifest")
        text = csv_path.read_text(encoding="utf-8")
        if "SUM(" in text or "let Source" in text:
            failures.append(f"{name} leaked restricted expression text")
    reports = {row["report_key"] for row in csv.DictReader((destination / indexed["report"]["csv_path"]).open(encoding="utf-8"))}
    bindings = list(csv.DictReader((destination / indexed["report_model_binding"]["csv_path"]).open(encoding="utf-8")))
    if any(row["report_key"] not in reports for row in bindings):
        failures.append("binding report_key missing from published report identities")
    result = {"ok": not failures, "failures": failures, "published": {name: published["tables"].get(name) for name in DE06D_TABLES}}
    output = ROOT / "docs" / "engineering" / "de06d-evidence" / "publication-validation.json"
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
