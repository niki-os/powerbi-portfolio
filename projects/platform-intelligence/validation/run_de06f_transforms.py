"""Retransform DE-06F Silver v2 baselines after contract and attribution fixes."""

from __future__ import annotations

import json
from pathlib import Path

from generate_silver_integration_validation_1 import persist_integration_suite
from platform_intelligence.silver_v2.context import TransformContext
from platform_intelligence.silver_v2.runner import transform

ROOT = Path(__file__).resolve().parents[1]


def run(bronze: Path, output: Path, baseline: str) -> dict:
    manifest = transform(TransformContext(ROOT, bronze, output, baseline, None))
    print(json.dumps({"baseline": baseline, "observations": manifest["observations_selected"], "elapsed_seconds": manifest["elapsed_seconds"]}), flush=True)
    return manifest


def main() -> int:
    persist_integration_suite(ROOT / "runtime" / "de06f-integration-bronze")
    run(ROOT / "runtime" / "de05-samples", ROOT / "runtime" / "de06f-metadata-silver", "kinfield-metadata-acquisition-1")
    run(ROOT / "runtime" / "de06f-operational-bronze", ROOT / "runtime" / "de06f-operational-silver", "kinfield-silver-operational-validation-1")
    run(ROOT / "runtime" / "de06f-integration-bronze", ROOT / "runtime" / "de06f-integration-silver", "kinfield-silver-integration-validation-1")
    run(Path(r"C:\Users\Niki2\AppData\Local\Temp\de06e-baseline-runtime"), ROOT / "runtime" / "de06f-historical-silver", "kinfield-evidence-4")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
