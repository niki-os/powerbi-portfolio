"""Power BI export and scenario reference checks. These do not execute DAX."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SAMPLE = PROJECT / "sample-data"


def _rows(name: str) -> list[dict[str, str]]:
    with (SAMPLE / f"{name}.csv").open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_export_manifest_matches_files() -> None:
    manifest = json.loads((SAMPLE / "export-manifest.json").read_text(encoding="utf-8"))
    assert manifest["evidence_generation_version"] == "kinfield-evidence-2"
    assert manifest["scoring_configuration"] == "kinfield-score-1"
    assert manifest["data_folder_placeholder"].startswith("C:/path/to/")
    for name, info in manifest["tables"].items():
        path = SAMPLE / f"{name}.csv"
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == info["sha256"]
        assert len(_rows(name)) == info["export_rows"]


def test_assessment_keys_and_default_trend() -> None:
    rows = _rows("DimAssessment")
    keys = [row["Assessment Key"] for row in rows]
    assert len(keys) == 8
    assert len(set(keys)) == 8
    trend = [row for row in rows if row["Is Default Trend"] == "True"]
    assert len(trend) == 7
    assert sum(row["Assessment Date"] == "2026-08-31" for row in trend) == 1
    assert any(row["Is Default Assessment"] == "True" and row["Assessment Date"] == "2026-12-15" for row in rows)
    assert {row["Assessment Version"] for row in rows if row["Assessment Date"] == "2026-08-31"} == {
        "kinfield-assessment-1",
        "kinfield-assessment-1-restated",
    }


def test_fact_grains_and_null_preservation() -> None:
    assert len(_rows("FactAssessmentKPI")) == 176
    assert len(_rows("FactAssessmentKPIScore")) == 176
    assert len(_rows("FactAssessmentSubject")) == 48
    assert len(_rows("FactAssessmentPlatform")) == 8
    assert len(_rows("FactCriticalCondition")) == 32
    assert len(_rows("FactImprovementOpportunity")) == 171
    blanks = [row for row in _rows("FactAssessmentKPI") if row["Actual Value"] == ""]
    assert blanks
    august = [
        row
        for row in _rows("FactAssessmentPlatform")
        if row["Assessment Key"].startswith("2026-08-31|")
    ]
    assert all(row["Official Platform Score"] == "" and row["Official Grade"] == "" for row in august)


def test_dimension_keys_and_referential_integrity() -> None:
    assessments = {row["Assessment Key"] for row in _rows("DimAssessment")}
    kpis = {row["KPI Key"] for row in _rows("DimKPI")}
    subjects = {row["Subject Key"] for row in _rows("DimSubject")}
    assert len(kpis) == 22
    assert len(subjects) == 6
    for row in _rows("FactAssessmentKPIScore"):
        assert row["Assessment Key"] in assessments
        assert row["KPI Key"] in kpis
        assert row["Subject Key"] in subjects
    for row in _rows("FactKPIContribution"):
        assert row["Assessment Key"] in assessments
        assert row["KPI Key"] in kpis


def test_scoring_configuration_export_and_precision() -> None:
    curves = {row["Curve Id"] for row in _rows("DimScoringCurve")}
    assert "incident_frequency_partial" in curves
    assert "consumption_without_creation" in curves
    december = next(row for row in _rows("FactAssessmentPlatform") if row["Assessment Key"].startswith("2026-12-15|"))
    expected = json.loads((PROJECT / "validation" / "expected_scoring.json").read_text(encoding="utf-8"))
    platform = next(
        row
        for row in expected["platform_scores"]
        if row["assessment_date"] == "2026-12-15" and row["assessment_version"] == "kinfield-assessment-1"
    )
    assert abs(float(december["Official Platform Score"]) - platform["official_platform_score"]) < 1e-12


def _interpolate(points: list[tuple[float, float]], value: float, below: float | None) -> float:
    ordered = sorted(points)
    if value < ordered[0][0]:
        return ordered[0][1] if below is None else below
    if value > ordered[-1][0]:
        return ordered[-1][1]
    for (x0, y0), (x1, y1) in zip(ordered, ordered[1:]):
        if x0 <= value <= x1:
            if x0 == x1:
                return y0
            return y0 + (y1 - y0) * (value - x0) / (x1 - x0)
    raise AssertionError(value)


def test_scenario_reference_calculations() -> None:
    config = json.loads((PROJECT / "config" / "scoring" / "kinfield-score-1.json").read_text(encoding="utf-8"))
    curves = {row["curve_id"]: row for row in config["curves"]}
    unused = [(point[0], point[1]) for point in curves["unused_content_rate"]["points"]]
    reuse = [(point[0], point[1]) for point in curves["model_reuse_rate"]["points"]]
    concentration = [(point[0], point[1]) for point in curves["concentration_of_attention"]["points"]]
    workload = curves["workload_to_license_alignment"]
    assert _interpolate(unused, 0.10, None) == 100
    assert _interpolate(unused, 0.30, None) == 60
    assert _interpolate(unused, 0.60, None) == 0
    assert _interpolate(reuse, 0.25, None) == 60
    assert abs(_interpolate(concentration, 0.30, None) - 50) < 1e-9
    assert _interpolate([(p[0], p[1]) for p in workload["points"]], 0.69, workload["below_first_point_score"]) == 0
    scores = {
        row["KPI Key"]: float(row["KPI Score"])
        for row in _rows("FactAssessmentKPIScore")
        if row["Assessment Key"] == "2026-12-15|kinfield-assessment-1"
        and row["Subject Key"] == "inventory_content_hygiene"
    }
    remaining = [scores["stale_content_rate"], scores["orphaned_content_rate"]]
    assert abs(sum(remaining) / len(remaining) - 42.347020933977454) < 1e-9
