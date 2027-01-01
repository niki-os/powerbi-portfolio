"""Capture local DE-07B.1 performance measurements."""

from __future__ import annotations

import json
import time
from pathlib import Path

from platform_intelligence.gold_v2.exploration import query
from platform_intelligence.gold_v2.io import read_parquet_rows

PROJECT = Path(__file__).resolve().parents[1]
SILVER = PROJECT / "runtime" / "de07a1-replay-silver" / "kinfield-evidence-4" / "silver-schema-0" / "current" / "tables"
GOLD = PROJECT / "runtime" / "de07b1-gold-v2" / "kinfield-evidence-4" / "gold-schema-0" / "current"
MANIFEST = json.loads((GOLD / "manifest.json").read_text(encoding="utf-8"))


def folder_stats(path: Path) -> dict:
    files = list(path.glob("*.parquet"))
    rows = 0
    for item in files:
        rows += len(read_parquet_rows(item))
    return {"files": len(files), "bytes": sum(item.stat().st_size for item in files), "rows": rows}


def peak_memory() -> dict:
    try:
        import psutil

        process = psutil.Process()
        info = process.memory_info()
        return {"rss_bytes": info.rss, "vms_bytes": info.vms, "method": "psutil.Process.memory_info after measurement process start"}
    except Exception:
        pass
    try:
        import ctypes
        from ctypes import wintypes

        class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        counters = PROCESS_MEMORY_COUNTERS()
        counters.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
        handle = ctypes.windll.kernel32.GetCurrentProcess()
        if ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
            return {
                "working_set_bytes": int(counters.WorkingSetSize),
                "peak_working_set_bytes": int(counters.PeakWorkingSetSize),
                "method": "Windows GetProcessMemoryInfo for the measurement process after Gold output inspection",
            }
        return {"status": "not_measured", "reason": "GetProcessMemoryInfo returned false"}
    except Exception as exc:
        return {"status": "not_measured", "reason": str(exc)}


def main() -> None:
    started = time.perf_counter()
    query(GOLD / "tables", "SELECT COUNT(*) AS n FROM fact_activity_attribution")
    query_seconds = time.perf_counter() - started
    incremental = {}
    incremental_path = PROJECT / "runtime" / "de07b1-incremental-validation.json"
    if incremental_path.is_file():
        incremental = json.loads(incremental_path.read_text(encoding="utf-8"))
    silver = folder_stats(SILVER)
    gold = folder_stats(GOLD / "tables")
    payload = {
        "silver_input": silver,
        "gold_output": gold,
        "historical_assessment_count": 8,
        "canonical_activity_events": 19997,
        "gold_attribution_rows": (MANIFEST.get("tables") or {}).get("fact_activity_attribution", {}).get("row_count"),
        "transformation_seconds": MANIFEST.get("elapsed_seconds"),
        "gold_output_rows": {name: item.get("row_count") for name, item in (MANIFEST.get("tables") or {}).items()},
        "duckdb_attribution_count_seconds": round(query_seconds, 3),
        "incremental": {
            "initial_full_seconds": incremental.get("initial_full_seconds"),
            "unchanged_incremental_seconds": incremental.get("unchanged_incremental_seconds"),
            "changed_attribute_seconds": incremental.get("changed_attribute_seconds"),
            "changed_access_seconds": incremental.get("changed_access_seconds"),
        },
        "peak_memory": peak_memory(),
        "attribution_to_event_ratio": None
        if not (MANIFEST.get("tables") or {}).get("fact_activity_attribution")
        else round(((MANIFEST.get("tables") or {}).get("fact_activity_attribution", {}).get("row_count") or 0) / 19997, 3),
        "notes": [
            "Local demonstration timings are not enterprise capacity claims.",
            "Attribution row count reflects assessment-specific materialization of Silver attribution grain.",
            "DE-10 remains the dedicated scale and storage-design phase.",
        ],
    }
    destination = PROJECT / "runtime" / "de07b1-performance-baseline.json"
    destination.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
