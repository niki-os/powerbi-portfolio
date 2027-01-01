"""Unit tests for Gold v2 historical selection and identity."""

from datetime import date

from platform_intelligence.gold_v2.identity import assessment_key, gold_key
from platform_intelligence.gold_v2.selection import (
    business_valid_on,
    effective_on,
    evidence_eligible,
    latest_as_of,
)


def test_assessment_identity_is_deterministic():
    assert assessment_key("2026-08-31", "kinfield-assessment-1") == "2026-08-31|kinfield-assessment-1"
    assert gold_key("a", "b") == gold_key("a", "b")
    assert gold_key("a", "b") != gold_key("a", "c")


def test_later_availability_does_not_expand_cutoff():
    assert evidence_eligible("2026-09-10T00:00:00Z", "2026-08-15", "2026-09-01T00:00:00Z") is False
    assert evidence_eligible("2026-09-10T00:00:00Z", "2026-08-15", "2026-09-16T00:00:00Z") is True


def test_replay_persistence_keeps_historical_observation():
    assert evidence_eligible("2026-12-16T00:00:00Z", "2026-06-30T23:59:59Z", "2026-07-01T00:00:00Z") is True
    assert evidence_eligible("2026-12-16T00:00:00Z", "2026-08-03T23:59:59Z", "2026-07-01T00:00:00Z") is False


def test_later_arrival_does_not_supersede_newer_source_state():
    rows = [
        {"workspace_key": "w1", "workspace_name": "Older name", "source_observation_id": "obs-old"},
        {"workspace_key": "w1", "workspace_name": "Newer name", "source_observation_id": "obs-new"},
    ]
    temporal = {
        "obs-old": {
            "source_observation_time": "2026-06-01T00:00:00Z",
            "evidence_availability_at": "2026-12-16T00:00:00Z",
        },
        "obs-new": {
            "source_observation_time": "2026-06-30T00:00:00Z",
            "evidence_availability_at": "2026-07-01T00:00:00Z",
        },
    }
    selected = latest_as_of(rows, temporal, "workspace_key", date(2026, 6, 30), "2026-07-01T00:00:00Z")
    assert selected["w1"]["workspace_name"] == "Newer name"


def test_complete_null_does_not_backfill_older_attribute():
    rows = [
        {"report_key": "r1", "workspace_key": "ws-june", "report_name": "June report", "source_observation_id": "obs-june", "completeness_status": "complete", "source_id": "powerbi.workspace_scanner"},
        {"report_key": "r1", "workspace_key": None, "report_name": "Later complete", "source_observation_id": "obs-later", "completeness_status": "complete", "source_id": "powerbi.workspace_scanner"},
    ]
    temporal = {
        "obs-june": {"source_observation_time": "2026-06-30T00:00:00Z", "evidence_availability_at": "2026-12-16T00:00:00Z", "completeness_status": "complete", "source_id": "powerbi.workspace_scanner"},
        "obs-later": {"source_observation_time": "2026-09-30T00:00:00Z", "evidence_availability_at": "2026-12-16T00:00:00Z", "completeness_status": "complete", "source_id": "powerbi.workspace_scanner"},
    }
    selected = latest_as_of(rows, temporal, "report_key", date(2026, 9, 30), "2026-10-01T00:00:00Z", observation_table="report_observation")
    assert selected["r1"]["workspace_key"] is None
    assert selected["r1"]["report_name"] == "Later complete"
    assert selected["r1"]["_attribute_provenance"]["workspace_key"]["carried_forward"] is False


def test_sparse_complete_source_does_not_clear_unexpressed_workspace():
    rows = [
        {"report_key": "r1", "workspace_key": "ws-june", "report_name": "Scanner name", "dataset_id": "model-1", "source_observation_id": "obs-scanner", "completeness_status": "complete", "source_id": "powerbi.workspace_scanner"},
        {"report_key": "r1", "workspace_key": None, "report_name": "Fabric name", "dataset_id": None, "source_observation_id": "obs-fabric", "completeness_status": "complete", "source_id": "fabric.items"},
    ]
    temporal = {
        "obs-scanner": {"source_observation_time": "2026-06-30T00:00:00Z", "evidence_availability_at": "2026-12-16T00:00:00Z", "completeness_status": "complete", "source_id": "powerbi.workspace_scanner"},
        "obs-fabric": {"source_observation_time": "2026-06-30T00:00:00Z", "evidence_availability_at": "2026-12-16T00:00:00Z", "completeness_status": "complete", "source_id": "fabric.items"},
    }
    selected = latest_as_of(rows, temporal, "report_key", date(2026, 6, 30), "2026-07-01T00:00:00Z", observation_table="report_observation")
    assert selected["r1"]["workspace_key"] == "ws-june"
    assert selected["r1"]["dataset_id"] == "model-1"
    assert selected["r1"]["report_name"] == "Fabric name"
    assert selected["r1"]["_attribute_provenance"]["workspace_key"]["source_authority"] == "powerbi.workspace_scanner"
    assert selected["r1"]["_attribute_provenance"]["workspace_key"]["carried_forward"] is False


def test_partial_omission_retains_last_known_attribute():
    rows = [
        {"report_key": "r1", "workspace_key": "ws-june", "report_name": "June report", "source_observation_id": "obs-june", "completeness_status": "complete"},
        {"report_key": "r1", "workspace_key": None, "report_name": "Later partial", "source_observation_id": "obs-later", "completeness_status": "partial"},
    ]
    temporal = {
        "obs-june": {"source_observation_time": "2026-06-30T00:00:00Z", "evidence_availability_at": "2026-12-16T00:00:00Z", "completeness_status": "complete"},
        "obs-later": {"source_observation_time": "2026-09-30T00:00:00Z", "evidence_availability_at": "2026-12-16T00:00:00Z", "completeness_status": "partial"},
    }
    selected = latest_as_of(rows, temporal, "report_key", date(2026, 9, 30), "2026-10-01T00:00:00Z")
    assert selected["r1"]["workspace_key"] == "ws-june"
    assert selected["r1"]["report_name"] == "Later partial"
    assert selected["r1"]["_attribute_provenance"]["workspace_key"]["confirmation_status"] == "last_known"
    assert selected["r1"]["_attribute_provenance"]["workspace_key"]["carried_forward"] is True


def test_explicit_clear_is_not_backfilled():
    rows = [
        {"workspace_key": "w1", "workspace_name": "Original", "source_observation_id": "obs-old", "completeness_status": "complete"},
        {"workspace_key": "w1", "workspace_name": "", "source_observation_id": "obs-new", "completeness_status": "complete"},
    ]
    temporal = {
        "obs-old": {"source_observation_time": "2026-06-01T00:00:00Z", "evidence_availability_at": "2026-12-16T00:00:00Z"},
        "obs-new": {"source_observation_time": "2026-06-30T00:00:00Z", "evidence_availability_at": "2026-12-16T00:00:00Z"},
    }
    selected = latest_as_of(rows, temporal, "workspace_key", date(2026, 6, 30), "2026-07-01T00:00:00Z")
    assert selected["w1"]["workspace_name"] == ""
    assert selected["w1"]["_attribute_provenance"]["workspace_name"]["selection_reason"] == "explicitly_cleared"


def test_effective_period_and_business_validity():
    assert effective_on("2026-04-01", "2026-06-30", date(2026, 6, 30)) is True
    assert effective_on("2026-04-01", "2026-06-30", date(2026, 7, 31)) is False
    assert business_valid_on("2026-07-01T00:00:00Z", date(2026, 6, 30)) is False
