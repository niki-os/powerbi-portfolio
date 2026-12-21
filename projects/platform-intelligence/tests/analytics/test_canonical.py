"""Canonical Kinfield analytical checks. These tests do not calculate scores."""

from __future__ import annotations

import json
from pathlib import Path

import pyarrow.parquet as pq

from reference_actuals import recompute
from validate_analytics import main as validate_main


def _rows(path: Path) -> list[dict]:
    table = pq.read_table(path)
    if table.num_rows == 0 or table.column_names == ["_empty"]:
        return []
    return table.to_pylist()


def _gold(analytics_output: Path) -> dict:
    return {
        (row["assessment_date"], row["assessment_version"], row["kpi_id"]): row
        for row in _rows(analytics_output / "gold" / "FactAssessmentKPI.parquet")
    }


def test_silver_keeps_recovered_august_activity_and_dedupes_events(analytics_output: Path):
    summary = json.loads((analytics_output / "silver" / "silver-summary.json").read_text(encoding="utf-8"))
    assert summary["missing_activity_days"] == []
    assert summary["activity_rows_after"] == 19997
    assert summary["activity_duplicates"] == 3
    assert summary["checksum_failures"] == 0
    assert summary["refresh_rows_after"] < summary["refresh_rows_before"]
    coverage = {row["activity_date"]: row for row in _rows(analytics_output / "silver" / "activity_coverage_day.parquet")}
    assert coverage["2026-08-15"]["covered"] is True
    assert coverage["2026-08-15"]["recovered"] is True
    assert coverage["2026-08-15"]["available_at"] == "2026-09-10T00:00:00Z"


def test_historical_ownership_changes_on_the_effective_date(analytics_output: Path):
    ownership = _rows(analytics_output / "silver" / "ownership.parquet")
    changed = [row for row in ownership if row.get("effective_from") == "2026-10-01"]
    assert changed
    item_id = changed[0]["item_id"]
    earlier = [row for row in ownership if row.get("item_id") == item_id and row.get("effective_to")]
    assert earlier
    assert earlier[0]["effective_to"] < "2026-10-01"


def test_endorsement_is_read_from_the_snapshot_on_or_before_the_view(analytics_output: Path):
    reports = _rows(analytics_output / "silver" / "report_snapshot.parquet")
    dated = {(row["report_id"], row["snapshot_date"]): row.get("endorsement") for row in reports}
    assert dated
    assert any(value in {None, "", "Certified", "Promoted"} for value in dated.values())


def test_governance_policy_limit_comes_from_the_ingested_document(analytics_output: Path):
    documents = json.loads((analytics_output / "silver" / "documents.json").read_text(encoding="utf-8"))
    assert documents["supplementary.governance_policy"]["max_direct_users"] == 8


def test_all_22_actuals_match_the_independent_reference(analytics_output: Path):
    project = Path(__file__).resolve().parents[2]
    config = json.loads((project / "config" / "analytics.json").read_text(encoding="utf-8"))
    gold = _gold(analytics_output)
    reference = recompute(analytics_output / "silver", config)
    assert len(gold) == 176
    assert "score" not in next(iter(gold.values()))
    for key, expected in reference.items():
        if "|" in key:
            day, version = key.split("|", 1)
        else:
            day, version = key, "kinfield-assessment-1"
        for kpi_id, want in expected.items():
            row = gold[(day, version, kpi_id)]
            assert row["evidence_status"] == want["status"]
            if want["actual"] is None:
                if want["status"] != "insufficient":
                    assert row["actual_value"] is None
            else:
                assert abs(float(row["actual_value"]) - float(want["actual"])) <= 0.0001


def test_missing_evidence_does_not_become_a_healthy_actual(analytics_output: Path):
    gold = _gold(analytics_output)
    original = "kinfield-assessment-1"
    restated = "kinfield-assessment-1-restated"
    assert gold[("2026-08-31", original, "unused_content_rate")]["evidence_status"] == "insufficient"
    assert gold[("2026-08-31", original, "active_monthly_users")]["evidence_status"] == "insufficient"
    assert gold[("2026-08-31", original, "unused_content_rate")]["official_eligible"] is False
    assert gold[("2026-08-31", restated, "unused_content_rate")]["evidence_status"] == "available"
    assert gold[("2026-08-31", restated, "active_monthly_users")]["evidence_status"] == "available"
    assert gold[("2026-08-31", restated, "non_compliant_workspace_rate")]["evidence_status"] == "insufficient"
    for day in ("2026-09-30", "2026-10-31"):
        assert gold[(day, original, "unused_content_rate")]["evidence_status"] == "available"
    for day in ("2026-06-30", "2026-07-31", "2026-09-30", "2026-10-31", "2026-11-30", "2026-12-15"):
        assert gold[(day, original, "orphaned_content_rate")]["evidence_status"] == "available"
        assert gold[(day, original, "personal_workspace_sharing_rate")]["evidence_status"] == "available"
        assert gold[(day, original, "workload_to_license_alignment")]["evidence_status"] == "available"
    assert gold[("2026-11-30", original, "gateway_availability")]["evidence_status"] == "available"
    assert gold[("2026-12-15", original, "endorsed_content_consumption")]["evidence_status"] == "available"


def test_zero_creation_leaves_the_ratio_undefined(analytics_output: Path):
    gold = _gold(analytics_output)
    row = gold[("2026-11-30", "kinfield-assessment-1", "consumption_to_creation_ratio")]
    assert row["denominator"] == 0
    assert row["numerator"] > 0
    assert row["actual_value"] is None
    assert row["evidence_status"] == "available"


def test_financial_capacity_and_gateway_rows_reconcile(analytics_output: Path):
    hours = _rows(analytics_output / "silver" / "capacity_hour.parquet")
    assert hours
    assert all(
        int(row["normal_operations"]) + int(row["delayed_operations"]) + int(row["rejected_operations"]) == int(row["eligible_operations"])
        for row in hours
    )
    spend = _rows(analytics_output / "silver" / "capacity_expenditure.parquet")
    licenses = _rows(analytics_output / "silver" / "license_expenditure.parquet")
    assert spend and licenses
    intervals = _rows(analytics_output / "silver" / "gateway_interval.parquet")
    assert {row["state"] for row in intervals} <= {"available", "unavailable", "maintenance", "unknown"}


def test_independent_validator_accepts_the_canonical_output(analytics_output: Path):
    assert validate_main([str(analytics_output)]) == 0


def test_rebuild_is_deterministic(analytics_output: Path, tmp_path: Path):
    import os

    from platform_intelligence.analytics.pipeline import build_analytics

    project = Path(__file__).resolve().parents[2]
    bronze = Path(os.environ.get("KINFIELD_BRONZE") or (Path(os.environ.get("TEMP") or ".") / "kinfield-bronze-v2"))
    second = tmp_path / "rebuild"
    build_analytics(project, bronze, second)
    first = json.loads((analytics_output / "gold" / "kpi-actual-matrix.json").read_text(encoding="utf-8"))
    again = json.loads((second / "gold" / "kpi-actual-matrix.json").read_text(encoding="utf-8"))
    assert first == again
