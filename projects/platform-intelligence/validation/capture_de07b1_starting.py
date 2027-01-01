"""Capture DE-07B starting Gold fingerprints before DE-07B.1 corrections."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from platform_intelligence.gold_v2.io import read_parquet_rows

PROJECT = Path(__file__).resolve().parents[1]
GOLD = PROJECT / "runtime" / "de07b-gold-v2" / "kinfield-evidence-4" / "gold-schema-0" / "current"
STARTING = PROJECT / "runtime" / "de07b1-starting-gold"
OUT = PROJECT / "runtime" / "de07b1-starting-fingerprints.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    if STARTING.exists():
        shutil.rmtree(STARTING)
    shutil.copytree(GOLD, STARTING)
    manifest = json.loads((GOLD / "manifest.json").read_text(encoding="utf-8"))
    fingerprints = {}
    for path in sorted((GOLD / "tables").glob("*.parquet")):
        fingerprints[path.stem] = {"sha256": sha256(path), "bytes": path.stat().st_size}
    kpis = read_parquet_rows(GOLD / "tables" / "fact_assessment_kpi.parquet")
    august = [
        {
            "assessment_version": row.get("assessment_version"),
            "kpi_id": row.get("kpi_id"),
            "numerator": row.get("numerator"),
            "denominator": row.get("denominator"),
            "actual_value": row.get("actual_value"),
            "evidence_status": row.get("evidence_status"),
            "official_eligible": row.get("official_eligible"),
        }
        for row in kpis
        if str(row.get("assessment_date"))[:10] == "2026-08-31"
    ]
    inactivity = [
        row
        for row in read_parquet_rows(GOLD / "tables" / "fact_content_inactivity.parquet")
        if row.get("artifact_id") == "075a6404-e6d9-559f-97bf-18eee5aba81d" and str(row.get("assessment_date"))[:10] == "2026-08-31"
    ]
    access = [
        row
        for row in read_parquet_rows(GOLD / "tables" / "fact_workspace_access_state.parquet")
        if row.get("workspace_id") == "7ba399b7-ccbf-5108-93eb-a564095418b9" and str(row.get("assessment_date"))[:10] == "2026-08-31"
    ]
    payload = {
        "gold_run_id": manifest.get("gold_run_id"),
        "elapsed_seconds": manifest.get("elapsed_seconds"),
        "table_counts": {name: item.get("row_count") for name, item in (manifest.get("tables") or {}).items()},
        "fingerprints": fingerprints,
        "august_kpis": august,
        "august_inactivity": inactivity,
        "august_access_row_count": len(access),
        "august_access_stamps": sorted({str(row.get("source_observation_time")) for row in access}),
        "starting_copy": str(STARTING),
    }
    OUT.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")
    print(OUT)


if __name__ == "__main__":
    main()
