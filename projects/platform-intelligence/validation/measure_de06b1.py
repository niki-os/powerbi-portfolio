"""Repeat local Silver v2 measurements for DE-06B.1."""

from __future__ import annotations

import json
import shutil
import statistics
import time
from pathlib import Path

from platform_intelligence.silver_v2.context import TransformContext
from platform_intelligence.silver_v2.runner import transform


def timed(project: Path, bronze: Path, output: Path, baseline: str, mode: str) -> dict:
    started = time.perf_counter()
    manifest = transform(TransformContext(project, bronze, output, baseline, None, mode=mode))
    elapsed = time.perf_counter() - started
    parquet_bytes = sum(path.stat().st_size for path in (output / baseline / "silver-schema-0" / "current" / "tables").glob("*.parquet"))
    return {
        "elapsed_seconds": round(elapsed, 3),
        "observations_selected": manifest["observations_selected"],
        "payloads_read": manifest["payloads_read"],
        "parsed_reuse": manifest["parsed_reuse"],
        "incremental_reuse": manifest.get("incremental_reuse", False),
        "parquet_bytes": parquet_bytes,
        "transform_version": manifest["transform_version"],
    }


def median_runs(project: Path, bronze: Path, baseline: str, mode: str, repeats: int = 3) -> dict:
    samples = []
    last = None
    for index in range(repeats):
        output = project / "runtime" / f"de06b1-measure-{baseline}-{mode}-{index}"
        if output.exists():
            shutil.rmtree(output)
        last = timed(project, bronze, output, baseline, mode)
        samples.append(last["elapsed_seconds"])
    last["median_elapsed_seconds"] = statistics.median(samples)
    last["samples"] = samples
    return last


def main() -> int:
    project = Path(__file__).resolve().parents[1]
    metadata_bronze = project / "runtime" / "de05-samples"
    validation_bronze = project / "runtime" / "silver-validation-1"
    incr_root = project / "runtime" / "de06b1-measure-incr"
    if incr_root.exists():
        shutil.rmtree(incr_root)
    transform(TransformContext(project, metadata_bronze, incr_root, "kinfield-metadata-acquisition-1", None, mode="full"))
    unchanged = timed(project, metadata_bronze, incr_root, "kinfield-metadata-acquisition-1", "incremental")
    publication_bytes = sum(path.stat().st_size for path in (project / "sample-data" / "silver").rglob("*") if path.is_file())
    result = {
        "execution_conditions": {
            "python": "local venv",
            "baselines": ["kinfield-metadata-acquisition-1", "kinfield-silver-validation-1"],
            "enterprise_extrapolation": False,
        },
        "metadata_full": median_runs(project, metadata_bronze, "kinfield-metadata-acquisition-1", "full"),
        "metadata_unchanged_incremental": unchanged,
        "validation_full": median_runs(project, validation_bronze, "kinfield-silver-validation-1", "full"),
        "publication_bytes": publication_bytes,
        "de10_notes": [
            "Parsed-payload reuse remains limited on these small baselines.",
            "Incremental new-evidence processing currently rebuilds the selected observation set.",
            "Enterprise-scale measurement remains deferred to DE-10.",
        ],
    }
    output = project / "docs" / "engineering" / "de06b1-evidence" / "performance-measurements.json"
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
