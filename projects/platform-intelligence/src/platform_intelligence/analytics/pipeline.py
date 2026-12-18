"""Rebuild Silver and Gold from a Bronze runtime directory."""

from __future__ import annotations

import json
import time
from pathlib import Path

from platform_intelligence.gold.build import build_gold
from platform_intelligence.silver.build import build_silver


def load_analytics_config(project_root: Path) -> dict:
    return json.loads((project_root / "config" / "analytics.json").read_text(encoding="utf-8"))


def build_analytics(project_root: Path, bronze_runtime: Path, output_dir: Path) -> dict:
    started = time.perf_counter()
    config = load_analytics_config(project_root)
    output_dir.mkdir(parents=True, exist_ok=True)
    silver = build_silver(bronze_runtime, output_dir)
    gold = build_gold(output_dir / "silver", output_dir, config)
    elapsed = time.perf_counter() - started
    summary = {
        "elapsed_seconds": round(elapsed, 3),
        "silver": silver,
        "gold": gold,
        "bronze_runtime": bronze_runtime.name,
        "output_dir": output_dir.name,
    }
    (output_dir / "analytics-summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return summary
