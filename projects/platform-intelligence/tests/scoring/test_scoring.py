"""Scoring engine tests. These tests do not change analytical actuals."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from platform_intelligence.scoring.config import ScoringConfigError, load_scoring_config, validate_scoring_config
from platform_intelligence.scoring.curves import interpolate, prorate_count_curve
from platform_intelligence.scoring.eligibility import scoring_eligibility
from platform_intelligence.scoring.kpi_scores import score_kpi
from platform_intelligence.scoring.platform_scores import apply_cap, grade_for
from platform_intelligence.scoring.subject_scores import score_subjects

PROJECT = Path(__file__).resolve().parents[2]
CONFIG = load_scoring_config(PROJECT / "config" / "scoring" / "kinfield-score-1.json")
CURVES = {row["curve_id"]: row for row in CONFIG["curves"]}


def test_configuration_is_valid():
    assert CONFIG["configuration_id"] == "kinfield-score-1"
    assert len(CONFIG["kpis"]) == 22


def test_configuration_rejects_missing_kpi():
    broken = json.loads((PROJECT / "config" / "scoring" / "kinfield-score-1.json").read_text(encoding="utf-8"))
    broken["kpis"] = broken["kpis"][:-1]
    with pytest.raises(ScoringConfigError):
        validate_scoring_config(broken)


def test_unused_content_curve_boundaries():
    curve = CURVES["unused_content_rate"]
    assert interpolate(0.10, curve) == 100
    assert interpolate(0.30, curve) == 60
    assert interpolate(0.50, curve) == 0
    assert interpolate(0.20, curve) == 80
    assert interpolate(0.0, curve) == 100
    assert interpolate(0.80, curve) == 0


def test_higher_is_better_and_target_range():
    assert interpolate(0.50, CURVES["model_reuse_rate"]) == 100
    assert interpolate(0.25, CURVES["model_reuse_rate"]) == 60
    assert interpolate(0.40, CURVES["concentration_of_attention"]) == 100
    assert interpolate(0.75, CURVES["concentration_of_attention"]) == 100
    assert interpolate(0.20, CURVES["concentration_of_attention"]) == 0
    assert interpolate(0.95, CURVES["concentration_of_attention"]) == 0
    assert interpolate(0.30, CURVES["concentration_of_attention"]) == pytest.approx(50)


def test_workload_cliff_below_seventy_percent():
    curve = CURVES["workload_to_license_alignment"]
    assert interpolate(0.70, curve) == 40
    assert interpolate(0.69, curve) == 0
    assert interpolate(1.0, curve) == 100


def test_percentage_inputs_are_fractions():
    assert interpolate(0.02, CURVES["refresh_failure_rate"]) == 100
    assert interpolate(2, CURVES["refresh_failure_rate"]) == 0


def test_incident_partial_month_proration():
    curve = prorate_count_curve(CURVES["incident_frequency"], 15, 31)
    assert curve["points"][1][0] == 2 * 15 / 31
    assert interpolate(0, curve) == 100


def test_missing_evidence_is_not_zero():
    row = {
        "kpi_id": "unused_content_rate",
        "assessment_date": "2026-08-31",
        "assessment_version": "kinfield-assessment-1",
        "actual_value": None,
        "unit": "ratio",
        "numerator": None,
        "denominator": None,
        "evidence_status": "insufficient",
        "evidence_coverage": 0.0,
        "official_eligible": False,
    }
    scored = score_kpi(row, CONFIG)
    assert scored["scoring_eligibility"] == "insufficient_evidence"
    assert scored["kpi_score"] is None


def test_available_but_not_official_is_not_scored():
    assert scoring_eligibility({"evidence_status": "available", "official_eligible": False}) == "insufficient_evidence"


def test_active_users_use_attainment():
    row = {
        "kpi_id": "active_monthly_users",
        "assessment_date": "2026-12-15",
        "assessment_version": "kinfield-assessment-1",
        "actual_value": 12,
        "unit": "users",
        "numerator": 12,
        "denominator": None,
        "evidence_status": "available",
        "evidence_coverage": 1.0,
        "official_eligible": True,
    }
    scored = score_kpi(row, CONFIG)
    assert scored["applicable_target"] == 12 * 15 / 31
    assert scored["kpi_score"] == 100


def test_no_creation_scores_consumption_target():
    row = {
        "kpi_id": "consumption_to_creation_ratio",
        "assessment_date": "2026-09-30",
        "assessment_version": "kinfield-assessment-1",
        "actual_value": None,
        "unit": "views_per_create",
        "numerator": 50,
        "denominator": 0,
        "evidence_status": "available",
        "evidence_coverage": 1.0,
        "official_eligible": True,
    }
    scored = score_kpi(row, CONFIG)
    assert scored["display_status"] == "No creation"
    assert scored["kpi_score"] == 100


def test_subject_weights_and_missing_evidence():
    rows = []
    for kpi_id, eligibility, score in [
        ("unused_content_rate", "scored", 90),
        ("stale_content_rate", "scored", 60),
        ("orphaned_content_rate", "insufficient_evidence", None),
    ]:
        rows.append(
            {
                "assessment_date": "2026-08-31",
                "assessment_version": "kinfield-assessment-1",
                "kpi_id": kpi_id,
                "subject_id": "inventory_content_hygiene",
                "scoring_eligibility": eligibility,
                "kpi_score": score,
                "relative_kpi_weight": 1,
                "evidence_coverage": 1.0 if eligibility == "scored" else 0.0,
            }
        )
    for subject_id, kpis in {
        "governance_security": ["individual_access_policy_violation_rate", "personal_workspace_sharing_rate", "non_compliant_workspace_rate", "elevated_access_sprawl"],
        "semantic_model_data_health": ["refresh_failure_rate", "long_running_refresh_rate", "model_reuse_rate", "gateway_dependency_rate"],
        "reliability_operations": ["incident_frequency", "gateway_availability", "capacity_throttling_rate"],
        "usage_adoption": ["active_monthly_users", "endorsed_content_consumption", "consumption_to_creation_ratio", "concentration_of_attention"],
        "finops_capacity": ["cost_per_active_user", "unused_capacity_cost", "capacity_utilization_efficiency", "workload_to_license_alignment"],
    }.items():
        for kpi_id in kpis:
            rows.append(
                {
                    "assessment_date": "2026-08-31",
                    "assessment_version": "kinfield-assessment-1",
                    "kpi_id": kpi_id,
                    "subject_id": subject_id,
                    "scoring_eligibility": "scored",
                    "kpi_score": 80,
                    "relative_kpi_weight": 1,
                    "evidence_coverage": 1.0,
                }
            )
    subjects = {row["subject_id"]: row for row in score_subjects(rows, CONFIG)}
    inventory = subjects["inventory_content_hygiene"]
    assert inventory["official_subject_score"] is None
    assert inventory["possible_lower_bound"] == (90 + 60 + 0) / 3
    assert inventory["possible_upper_bound"] == (90 + 60 + 100) / 3
    assert subjects["governance_security"]["official_subject_score"] == 80
    assert abs(sum(row["effective_relative_weight"] for row in subjects.values()) - 1) < 1e-12


def test_not_applicable_redistribution():
    rows = [
        {
            "assessment_date": "2026-06-30",
            "assessment_version": "kinfield-assessment-1",
            "kpi_id": "unused_content_rate",
            "subject_id": "inventory_content_hygiene",
            "scoring_eligibility": "scored",
            "kpi_score": 90,
            "relative_kpi_weight": 1,
            "evidence_coverage": 1.0,
        },
        {
            "assessment_date": "2026-06-30",
            "assessment_version": "kinfield-assessment-1",
            "kpi_id": "stale_content_rate",
            "subject_id": "inventory_content_hygiene",
            "scoring_eligibility": "scored",
            "kpi_score": 60,
            "relative_kpi_weight": 1,
            "evidence_coverage": 1.0,
        },
        {
            "assessment_date": "2026-06-30",
            "assessment_version": "kinfield-assessment-1",
            "kpi_id": "orphaned_content_rate",
            "subject_id": "inventory_content_hygiene",
            "scoring_eligibility": "not_applicable",
            "kpi_score": None,
            "relative_kpi_weight": 1,
            "evidence_coverage": 1.0,
        },
    ]
    subject = score_subjects(rows, CONFIG)[0]
    assert subject["official_subject_score"] == 75
    assert subject["weight_redistributed"] is True


def test_grade_boundaries_and_caps():
    assert grade_for(90, CONFIG) == "A"
    assert grade_for(89.999, CONFIG) == "B"
    assert grade_for(80, CONFIG) == "B"
    assert grade_for(79.999, CONFIG) == "C"
    assert grade_for(70, CONFIG) == "C"
    assert grade_for(60, CONFIG) == "D"
    assert grade_for(59.999, CONFIG) == "F"
    assert apply_cap(94, 79) == 79
    assert apply_cap(70, 79) == 70
    assert apply_cap(79, 79) == 79
    assert round(89.96, 1) == 90.0
    assert grade_for(89.96, CONFIG) == "B"
