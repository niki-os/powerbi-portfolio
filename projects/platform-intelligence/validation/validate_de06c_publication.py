"""Validate DE-06C repository publication against runtime Parquet."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pyarrow.parquet as pq

from platform_intelligence.silver_v2.publication import RESTRICTED_TABLES, publish_samples
from platform_intelligence.silver_v2.storage import table_to_rows
from validate_de06c import DE06C_TABLES

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    current = ROOT / "runtime" / "silver-v2" / "kinfield-metadata-acquisition-1" / "silver-schema-0" / "current"
    destination = ROOT / "sample-data" / "silver"
    manifest = json.loads((current / "manifest.json").read_text(encoding="utf-8"))
    published = publish_samples(ROOT, current / "tables", destination, manifest)
    failures = []
    index = list(csv.DictReader((destination / "table-index.csv").open(encoding="utf-8")))
    indexed = {row["table_name"]: row for row in index}
    for name in DE06C_TABLES:
        if name in RESTRICTED_TABLES:
            if indexed.get(name, {}).get("publication_status") != "restricted_not_published":
                failures.append(f"{name} missing restricted disposition")
            if (destination / "model_structure" / f"{name}.csv").exists() or (destination / "report_structure" / f"{name}.csv").exists():
                failures.append(f"{name} restricted CSV published")
            continue
        runtime_rows = table_to_rows(pq.read_table(current / "tables" / f"{name}.parquet"))
        csv_path = destination / indexed[name]["csv_path"]
        published_rows = list(csv.DictReader(csv_path.open(encoding="utf-8")))
        if len(published_rows) != len(runtime_rows):
            failures.append(f"{name} row count {len(published_rows)} != {len(runtime_rows)}")
        if name not in published["tables"]:
            failures.append(f"{name} missing from sample manifest")
    pages = list(csv.DictReader((destination / indexed["report_page"]["csv_path"]).open(encoding="utf-8")))
    visuals = list(csv.DictReader((destination / indexed["report_visual"]["csv_path"]).open(encoding="utf-8")))
    reports = {row["report_key"] for row in csv.DictReader((destination / indexed["report"]["csv_path"]).open(encoding="utf-8"))}
    if not pages or any(row["report_key"] not in reports for row in pages):
        failures.append("report to page join broken")
    page_keys = {row["page_key"] for row in pages}
    if not visuals or any(row["page_key"] not in page_keys for row in visuals):
        failures.append("page to visual join broken")
    try:
        publish_samples(ROOT, current / "tables", destination, {**manifest, "origins": ["enterprise"]})
        failures.append("enterprise origin was not rejected")
    except Exception:
        pass
    result = {"ok": not failures, "failures": failures, "published_tables": len(published["tables"])}
    evidence = ROOT / "docs" / "engineering" / "de06c-evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    (evidence / "publication-validation.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
