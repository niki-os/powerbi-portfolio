"""Evidence-refinement checks. These tests do not calculate scores."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pyarrow.parquet as pq

from platform_intelligence.config import load_project
from platform_intelligence.replay import recover_activity, replay_kinfield
from tests.conftest import PROJECT


def _rows(path: Path) -> list[dict]:
    table = pq.read_table(path)
    if table.num_rows == 0 or table.column_names == ["_empty"]:
        return []
    return table.to_pylist()


def test_lifecycle_ages_follow_created_dates_not_first_snapshot(analytics_output: Path):
    lifecycle = {row["content_id"]: row for row in _rows(analytics_output / "silver" / "content_lifecycle.parquet")}
    index = json.loads((PROJECT / "fixtures" / "kinfield" / "scenario-index.json").read_text(encoding="utf-8"))
    assessment = date(2026, 6, 30)
    for key, expected in (("report-age-91", 91), ("report-age-90", 90), ("report-age-89", 89)):
        created = date.fromisoformat(lifecycle[index["entities"][key]]["created_at"][:10])
        assert (assessment - created).days == expected
    models = _rows(analytics_output / "silver" / "model_snapshot.parquet")
    assert all(row.get("created_at") in {None, ""} for row in models)


def test_empty_license_and_permission_observations_are_distinct_from_missing(analytics_output: Path):
    licenses = _rows(analytics_output / "silver" / "license_detail.parquet")
    june = [row for row in licenses if row.get("snapshot_date") == "2026-06-30"]
    assert any(row.get("sku_part_number") is None for row in june)
    assert any(row.get("sku_part_number") == "POWER_BI_PRO" for row in june)
    permissions = _rows(analytics_output / "silver" / "item_permission.parquet")
    assert any(row.get("observation_kind") == "empty" for row in permissions)
    assert any(row.get("observation_kind") == "grant" for row in permissions)
    ownership = _rows(analytics_output / "silver" / "ownership.parquet")
    assert any(row.get("owner_status") == "absent" for row in ownership)


def test_exceptions_are_effective_dated(analytics_output: Path):
    exceptions = _rows(analytics_output / "silver" / "governance_exception.parquet")
    assert any(row.get("effective_from") == "2026-12-01" for row in exceptions)
    assert any(row.get("effective_to") == "2026-06-30" for row in exceptions)
    assert any(row.get("approval_status") == "revoked" for row in exceptions)
    gold = {
        (row["assessment_date"], row["kpi_id"]): row
        for row in _rows(analytics_output / "gold" / "FactAssessmentKPI.parquet")
        if row["assessment_version"] == "kinfield-assessment-1"
    }
    assert gold[("2026-07-31", "individual_access_policy_violation_rate")]["actual_value"] > 0
    assert gold[("2026-12-15", "individual_access_policy_violation_rate")]["actual_value"] == 0


def test_complete_assessments_are_official_and_original_august_is_not(analytics_output: Path):
    rows = _rows(analytics_output / "gold" / "FactAssessmentKPI.parquet")
    for day in ("2026-06-30", "2026-07-31", "2026-09-30", "2026-10-31", "2026-11-30", "2026-12-15"):
        subset = [row for row in rows if row["assessment_date"] == day and row["assessment_version"] == "kinfield-assessment-1"]
        assert len(subset) == 22
        assert all(row["official_eligible"] for row in subset)
    august = [row for row in rows if row["assessment_date"] == "2026-08-31" and row["assessment_version"] == "kinfield-assessment-1"]
    assert any(not row["official_eligible"] for row in august)
    restated = [row for row in rows if row["assessment_version"] == "kinfield-assessment-1-restated"]
    assert restated
    assert {row["assessment_date"] for row in restated} == {"2026-08-31"}


def test_recovery_ingestion_keeps_event_time_and_availability_apart(tmp_path: Path):
    config = load_project(PROJECT)
    replay_kinfield(
        config,
        tmp_path,
        PROJECT / "fixtures" / "kinfield",
        snapshot_limit=1,
        activity_windows=[(date(2026, 8, 14), date(2026, 8, 14))],
    )
    summary = recover_activity(config, tmp_path, PROJECT / "fixtures" / "kinfield")
    assert summary["recovered_day"] == "2026-08-15"
    assert summary["available_at"] == "2026-09-10T00:00:00Z"
    assert summary["observation_at"].startswith("2026-08-15")
    assert summary["extracted_at"].startswith("2026-09-10")
    assert summary["completeness_status"] == "complete"
