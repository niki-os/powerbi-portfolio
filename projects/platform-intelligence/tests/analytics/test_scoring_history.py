"""Historical scoring persistence and reconciliation."""

from __future__ import annotations

from pathlib import Path

import pyarrow.parquet as pq

from platform_intelligence.scoring.pipeline import run_assessments
from validate_scoring import main as validate_scoring

PROJECT = Path(__file__).resolve().parents[2]


def test_historical_scoring_preserves_actuals_and_counts(analytics_output: Path):
    before = pq.read_table(analytics_output / "gold" / "FactAssessmentKPI.parquet").to_pylist()
    summary = run_assessments(PROJECT, analytics_output)
    after = pq.read_table(analytics_output / "gold" / "FactAssessmentKPI.parquet").to_pylist()
    assert before == after
    assert summary["kpi_score_rows"] == 176
    assert summary["subject_rows"] == 48
    assert summary["platform_rows"] == 8
    assert summary["critical_rows"] == 32
    rerun = run_assessments(PROJECT, analytics_output)
    scores = pq.read_table(analytics_output / "gold" / "FactAssessmentKPIScore.parquet").to_pylist()
    assert rerun["kpi_score_rows"] == 176
    assert len(scores) == 176
    platforms = pq.read_table(analytics_output / "gold" / "FactAssessmentPlatform.parquet").to_pylist()
    incomplete = [row for row in platforms if row["assessment_completeness"] != "complete"]
    assert len(incomplete) == 2
    assert all(row["official_grade"] is None for row in incomplete)
    assert validate_scoring([str(analytics_output)]) == 0
