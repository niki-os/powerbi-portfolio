"""Validate published DE-06F Silver samples against runtime manifests and indexes."""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = {
    "metadata": ROOT / "sample-data" / "silver",
    "historical": ROOT / "sample-data" / "silver" / "baselines" / "historical-kinfield-evidence-4",
    "operational": ROOT / "sample-data" / "silver" / "baselines" / "operational-validation",
    "integration": ROOT / "sample-data" / "silver" / "baselines" / "integration-validation",
}


def main() -> int:
    results = {}
    ok = True
    for label, destination in SAMPLES.items():
        index = list(csv.DictReader((destination / "table-index.csv").open(encoding="utf-8")))
        missing = []
        restricted = []
        for row in index:
            if row["publication_status"] == "restricted_not_published":
                restricted.append(row["table_name"])
                if row.get("csv_path"):
                    missing.append(row["table_name"])
                continue
            path = destination / row["csv_path"]
            if not path.is_file():
                missing.append(row["table_name"])
        results[label] = {
            "tables": len(index),
            "restricted": restricted,
            "missing_csv": missing,
            "baseline": index[0]["evidence_baseline"] if index else None,
        }
        if missing or len(index) < 89:
            ok = False
    out = ROOT / "docs" / "engineering" / "de06f-evidence" / "publication-validation.json"
    out.write_text(json.dumps({"ok": ok, "results": results}, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": ok, "results": results}, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
