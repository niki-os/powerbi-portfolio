"""Run the historical analytical regression required by DE-07B.1."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

PYTHON = sys.executable
EXPECTED_ANALYTICS = "8F5E0ABED6E04A20F319BE7F561B0E9ED5D3507983D56AFB117DE94A0A084F59"
EXPECTED_SCORING = "33D7B5526239ABB75F2BC3F1DA48130ABEA7A6B48D8F5A933BDEA2D3ACD4BF22"
EXPECTED_SCORE = 71.64272297979521


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def run(command: list[str], cwd: Path, env: dict, log: list[dict]) -> None:
    started = time.perf_counter()
    completed = subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True)
    elapsed = time.perf_counter() - started
    record = {
        "command": command,
        "exit_code": completed.returncode,
        "elapsed_seconds": round(elapsed, 3),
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
    runtime = temp / "de07b1-regression-runtime"
    analytics = temp / "de07b1-regression-analytics"
    export = temp / "de07b1-regression-export"
    scoring_export = temp / "de07b1-regression-scoring-export"
    env = os.environ.copy()
    env["PYTHONPATH"] = str(project / "src") + os.pathsep + str(project) + os.pathsep + str(project / "validation")
    env["PYTHONUNBUFFERED"] = "1"
    log: list[dict] = []
    module = [PYTHON, "-m", "platform_intelligence", "--project", str(project)]
    run(module + ["generate"], project, env, log)
    run(module + ["validate-evidence"], project, env, log)
    run(module + ["--runtime", str(runtime), "replay"], project, env, log)
    run(module + ["--runtime", str(runtime), "recover-activity"], project, env, log)
    run(module + ["--runtime", str(runtime), "verify-bronze-integrity"], project, env, log)
    run(module + ["build-analytics", "--bronze", str(runtime), "--output", str(analytics)], project, env, log)
    run(module + ["run-assessments", "--output", str(analytics)], project, env, log)
    run([PYTHON, str(project / "validation" / "validate_analytics.py"), str(analytics)], project, env, log)
    run([PYTHON, str(project / "validation" / "validate_inventory_hygiene.py"), str(analytics)], project, env, log)
    run([PYTHON, str(project / "validation" / "validate_scoring.py"), str(analytics)], project, env, log)
    run(module + ["export-analytics", "--output", str(analytics), "--export", str(export)], project, env, log)
    run(module + ["export-scoring", "--output", str(analytics), "--export", str(scoring_export)], project, env, log)
    analytics_hash = sha256(project / "validation" / "expected_analytics.json")
    scoring_hash = sha256(project / "validation" / "expected_scoring.json")
    score = None
    inspect = subprocess.run(module + ["inspect-assessment", "--output", str(analytics)], cwd=project, env=env, capture_output=True, text=True)
    log.append({"command": module + ["inspect-assessment", "--output", str(analytics)], "exit_code": inspect.returncode, "stdout": inspect.stdout[-4000:], "stderr": inspect.stderr[-4000:]})
    try:
        payload = json.loads(inspect.stdout)
        rows = payload if isinstance(payload, list) else payload.get("assessments") or payload.get("rows") or [payload]
        for row in rows:
            if isinstance(row, dict) and row.get("assessment_date") == "2026-12-15" and row.get("assessment_version") == "kinfield-assessment-1":
                score = row.get("official_platform_score")
                break
    except json.JSONDecodeError:
        for line in inspect.stdout.splitlines():
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if row.get("assessment_date") == "2026-12-15" and row.get("assessment_version") == "kinfield-assessment-1":
                score = row.get("official_platform_score")
                break
    result = {
        "ok": analytics_hash == EXPECTED_ANALYTICS and scoring_hash == EXPECTED_SCORING and score == EXPECTED_SCORE and inspect.returncode == 0,
        "analytics_hash": analytics_hash,
        "scoring_hash": scoring_hash,
        "expected_analytics_hash": EXPECTED_ANALYTICS,
        "expected_scoring_hash": EXPECTED_SCORING,
        "official_platform_score": score,
        "expected_score": EXPECTED_SCORE,
        "inspect_exit_code": inspect.returncode,
        "expected_results_regenerated": False,
        "commands": log,
    }
    destination = project / "runtime" / "de07b1-legacy-regression.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in result if key != "commands"}, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
