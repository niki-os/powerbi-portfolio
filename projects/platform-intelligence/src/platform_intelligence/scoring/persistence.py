"""Write scoring outputs without changing analytical actuals."""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from platform_intelligence.silver.build import _write


def _csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    columns = sorted({key for row in rows for key in row})
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow({column: _cell(row.get(column)) for column in columns})


def _cell(value):
    if isinstance(value, (dict, list)):
        return json.dumps(value, sort_keys=True)
    return value


def _flatten_platform(row: dict) -> dict:
    flat = dict(row)
    contributions = flat.pop("subject_contributions", {}) or {}
    for subject_id, score in contributions.items():
        flat[f"subject_score_{subject_id}"] = score
    return flat


def persist_scoring(gold_dir: Path, config: dict, tables: dict, publication: dict) -> dict:
    gold_dir.mkdir(parents=True, exist_ok=True)
    written = {}
    for name, rows in tables.items():
        payload = [_flatten_platform(row) if name == "FactAssessmentPlatform" else row for row in rows]
        _write(gold_dir / f"{name}.parquet", payload)
        _csv(gold_dir / f"{name}.csv", payload)
        written[name] = len(payload)
    reference = _reference_tables(config)
    for name, rows in reference.items():
        _write(gold_dir / f"{name}.parquet", rows)
        _csv(gold_dir / f"{name}.csv", rows)
        written[name] = len(rows)
    manifest = {
        "scoring_configuration_version": config["configuration_id"],
        "evidence_generation_version": publication.get("evidence_generation_version"),
        "scoring_run_id": publication["scoring_run_id"],
        "simulated_publication_time": publication.get("simulated_publication_time"),
        "actual_execution_time": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tables": written,
        "official_configuration": publication.get("official_configuration", True),
    }
    (gold_dir / "scoring-manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def _reference_tables(config: dict) -> dict:
    curves = []
    points = []
    for curve in config["curves"]:
        curves.append(
            {
                "curve_id": curve["curve_id"],
                "direction": curve["direction"],
                "input_unit": curve["input_unit"],
                "configuration_id": config["configuration_id"],
            }
        )
        for index, point in enumerate(curve["points"], start=1):
            points.append(
                {
                    "curve_id": curve["curve_id"],
                    "point_order": index,
                    "input_value": point[0],
                    "score": point[1],
                    "configuration_id": config["configuration_id"],
                }
            )
    return {
        "DimScoringConfiguration": [
            {
                "configuration_id": config["configuration_id"],
                "version": config["version"],
                "effective_date": config["effective_date"],
                "label": config["label"],
            }
        ],
        "DimScoringCurve": curves,
        "FactScoringCurvePoint": points,
        "DimSubjectWeight": [
            {
                "configuration_id": config["configuration_id"],
                "subject_id": row["subject_id"],
                "relative_weight": row["relative_weight"],
            }
            for row in config["subjects"]
        ],
        "DimKPIWeight": [
            {
                "configuration_id": config["configuration_id"],
                "kpi_id": row["kpi_id"],
                "subject_id": row["subject_id"],
                "relative_weight": row["relative_weight"],
                "direction": row["direction"],
                "curve_id": row["curve_id"],
            }
            for row in config["kpis"]
        ],
        "DimGradeBoundary": [
            {
                "configuration_id": config["configuration_id"],
                "grade": row["grade"],
                "minimum": row["minimum"],
                "maximum": row["maximum"],
                "maximum_inclusive": row["maximum_inclusive"],
            }
            for row in config["grades"]
        ],
        "DimCriticalCondition": [
            {
                "configuration_id": config["configuration_id"],
                "condition_id": row["condition_id"],
                "name": row["name"],
                "cap": row["cap"],
                "threshold": row.get("threshold", row.get("threshold_hours")),
                "scope": row["scope"],
            }
            for row in config["critical_conditions"]
        ],
    }
