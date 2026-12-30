"""Validate legacy Silver and Gold export artifacts from the isolated DE-06B.1 regression."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

PYTHON = sys.executable


def run(command: list[str], cwd: Path, env: dict, log: list[dict]) -> None:
    started = time.perf_counter()
    completed = subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True)
    record = {
        "command": command,
        "exit_code": completed.returncode,
        "elapsed_seconds": round(time.perf_counter() - started, 3),
        "stdout": completed.stdout[-4000:],
        "stderr": completed.stderr[-4000:],
    }
    log.append(record)
    print(json.dumps({"command": command, "exit_code": completed.returncode, "elapsed_seconds": record["elapsed_seconds"]}), flush=True)
    if completed.returncode != 0:
        raise SystemExit(completed.returncode)


def main() -> int:
    project = Path(__file__).resolve().parents[1]
    temp = Path(os.environ.get("TEMP") or os.environ.get("TMP") or ".")
    analytics = temp / "de06b1-baseline-analytics"
    export_analytics = temp / "de06b1-export-analytics"
    export_scoring = temp / "de06b1-export-scoring"
    env = os.environ.copy()
    env["PYTHONPATH"] = str(project / "src") + os.pathsep + str(project)
    env["PYTHONUNBUFFERED"] = "1"
    log: list[dict] = []
    module = [PYTHON, "-m", "platform_intelligence", "--project", str(project)]
    run(module + ["validate-silver", "--output", str(analytics)], project, env, log)
    run(module + ["export-analytics", "--output", str(analytics), "--export", str(export_analytics)], project, env, log)
    run(module + ["export-scoring", "--output", str(analytics), "--export", str(export_scoring)], project, env, log)
    silver_summary = json.loads((analytics / "silver" / "silver-summary.json").read_text(encoding="utf-8"))
    analytics_csv = sorted(path.name for path in export_analytics.glob("*.csv"))
    scoring_csv = sorted(path.name for path in export_scoring.glob("*.csv"))
    result = {
        "ok": silver_summary.get("activity_rows_after") == 19997 and silver_summary.get("checksum_failures") == 0 and len(analytics_csv) > 0 and len(scoring_csv) > 0,
        "legacy_silver_activity_rows": silver_summary.get("activity_rows_after"),
        "legacy_silver_checksum_failures": silver_summary.get("checksum_failures"),
        "export_analytics_files": analytics_csv,
        "export_scoring_files": scoring_csv,
        "commands": log,
    }
    output = project / "docs" / "engineering" / "de06b1-evidence" / "legacy-export-validation.json"
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in result if key != "commands"}, indent=2), flush=True)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
