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


def test_null_attribute_backfill_does_not_use_later_state():
    rows = [
        {"report_key": "r1", "workspace_key": "ws-june", "report_name": "June report", "source_observation_id": "obs-june"},
        {"report_key": "r1", "workspace_key": None, "report_name": "Later partial", "source_observation_id": "obs-later"},
    ]
    temporal = {
        "obs-june": {"source_observation_time": "2026-06-30T00:00:00Z", "evidence_availability_at": "2026-12-16T00:00:00Z"},
        "obs-later": {"source_observation_time": "2026-09-30T00:00:00Z", "evidence_availability_at": "2026-12-16T00:00:00Z"},
    }
    selected = latest_as_of(rows, temporal, "report_key", date(2026, 9, 30), "2026-10-01T00:00:00Z")
    assert selected["r1"]["workspace_key"] == "ws-june"
    assert selected["r1"]["report_name"] == "Later partial"


def test_effective_period_and_business_validity():
    assert effective_on("2026-04-01", "2026-06-30", date(2026, 6, 30)) is True
    assert effective_on("2026-04-01", "2026-06-30", date(2026, 7, 31)) is False
    assert business_valid_on("2026-07-01T00:00:00Z", date(2026, 6, 30)) is False
