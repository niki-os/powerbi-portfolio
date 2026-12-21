"""Load and validate a versioned scoring configuration."""

from __future__ import annotations

import json
from pathlib import Path

APPROVED_KPIS = [
    "unused_content_rate",
    "stale_content_rate",
    "orphaned_content_rate",
    "individual_access_policy_violation_rate",
    "personal_workspace_sharing_rate",
    "non_compliant_workspace_rate",
    "elevated_access_sprawl",
    "refresh_failure_rate",
    "long_running_refresh_rate",
    "model_reuse_rate",
    "gateway_dependency_rate",
    "incident_frequency",
    "gateway_availability",
    "capacity_throttling_rate",
    "active_monthly_users",
    "endorsed_content_consumption",
    "consumption_to_creation_ratio",
    "concentration_of_attention",
    "cost_per_active_user",
    "unused_capacity_cost",
    "capacity_utilization_efficiency",
    "workload_to_license_alignment",
]
APPROVED_SUBJECTS = [
    "inventory_content_hygiene",
    "governance_security",
    "semantic_model_data_health",
    "reliability_operations",
    "usage_adoption",
    "finops_capacity",
]
DIRECTIONS = {"lower_is_better", "higher_is_better", "target_range"}
CRITICAL_IDS = {
    "open_severity_1_incident",
    "excessive_rejected_capacity_operations",
    "significant_production_gateway_outage",
    "unauthorized_guest_administrator",
}


class ScoringConfigError(ValueError):
    """Raised when a scoring configuration cannot be used."""


def default_config_path(project_root: Path) -> Path:
    return project_root / "config" / "scoring" / "kinfield-score-1.json"


def load_scoring_config(path: Path) -> dict:
    payload = json.loads(path.read_text(encoding="utf-8"))
    validate_scoring_config(payload)
    return payload


def validate_scoring_config(config: dict) -> None:
    errors: list[str] = []
    if not config.get("configuration_id"):
        errors.append("configuration_id is required")
    if not config.get("version"):
        errors.append("version is required")
    if not config.get("effective_date"):
        errors.append("effective_date is required")

    subjects = config.get("subjects") or []
    subject_ids = [row.get("subject_id") for row in subjects]
    if sorted(subject_ids) != sorted(APPROVED_SUBJECTS):
        errors.append("subjects must be the six approved subject identifiers")
    if len(subject_ids) != len(set(subject_ids)):
        errors.append("duplicate subject identifiers")
    for row in subjects:
        weight = row.get("relative_weight")
        if not isinstance(weight, (int, float)) or weight < 0:
            errors.append(f"negative or invalid subject weight for {row.get('subject_id')}")
    if subjects and sum(row.get("relative_weight") or 0 for row in subjects) == 0:
        errors.append("zero total subject weight")

    kpis = config.get("kpis") or []
    kpi_ids = [row.get("kpi_id") for row in kpis]
    if sorted(kpi_ids) != sorted(APPROVED_KPIS):
        errors.append("configuration must contain exactly the 22 approved KPI identifiers")
    if len(kpi_ids) != len(set(kpi_ids)):
        errors.append("duplicate KPI identifiers")
    curves = {row.get("curve_id"): row for row in config.get("curves") or []}
    if len(curves) != len(config.get("curves") or []):
        errors.append("duplicate curve identifiers")
    for row in kpis:
        if row.get("subject_id") not in APPROVED_SUBJECTS:
            errors.append(f"invalid subject assignment for {row.get('kpi_id')}")
        weight = row.get("relative_weight")
        if not isinstance(weight, (int, float)) or weight < 0:
            errors.append(f"negative or invalid KPI weight for {row.get('kpi_id')}")
        if row.get("direction") not in DIRECTIONS:
            errors.append(f"unsupported scoring direction for {row.get('kpi_id')}")
        if row.get("curve_id") not in curves:
            errors.append(f"missing curve for {row.get('kpi_id')}")
        extra = row.get("no_creation_curve_id")
        if extra and extra not in curves:
            errors.append(f"missing special-case curve for {row.get('kpi_id')}")
    for subject_id in APPROVED_SUBJECTS:
        members = [row for row in kpis if row.get("subject_id") == subject_id]
        if members and sum(row.get("relative_weight") or 0 for row in members) == 0:
            errors.append(f"zero total KPI weight in {subject_id}")

    for curve in config.get("curves") or []:
        points = curve.get("points") or []
        if len(points) < 2:
            errors.append(f"curve {curve.get('curve_id')} needs at least two points")
            continue
        xs = []
        for point in points:
            if not isinstance(point, list) or len(point) != 2:
                errors.append(f"invalid curve point in {curve.get('curve_id')}")
                continue
            x, score = point
            if not isinstance(x, (int, float)) or not isinstance(score, (int, float)):
                errors.append(f"non-numeric curve point in {curve.get('curve_id')}")
                continue
            if score < 0 or score > 100:
                errors.append(f"score outside 0-100 in {curve.get('curve_id')}")
            xs.append(x)
        if xs != sorted(xs) or len(xs) != len(set(xs)):
            errors.append(f"curve points must be strictly increasing in {curve.get('curve_id')}")
        if curve.get("direction") not in DIRECTIONS:
            errors.append(f"unsupported curve direction for {curve.get('curve_id')}")
        below = curve.get("below_first_point_score")
        if below is not None and (below < 0 or below > 100):
            errors.append(f"below-first score outside 0-100 in {curve.get('curve_id')}")

    grades = config.get("grades") or []
    if [row.get("grade") for row in grades] != ["A", "B", "C", "D", "F"]:
        errors.append("grade boundaries must list A, B, C, D, and F")
    previous_min = 101
    for row in grades:
        minimum = row.get("minimum")
        maximum = row.get("maximum")
        if not isinstance(minimum, (int, float)) or not isinstance(maximum, (int, float)):
            errors.append("grade bounds must be numeric")
            continue
        if minimum > maximum or maximum > previous_min:
            errors.append("contradictory grade boundaries")
        previous_min = minimum

    conditions = config.get("critical_conditions") or []
    condition_ids = [row.get("condition_id") for row in conditions]
    if set(condition_ids) != CRITICAL_IDS or len(condition_ids) != 4:
        errors.append("configuration must define the four approved critical conditions")
    for row in conditions:
        cap = row.get("cap")
        if not isinstance(cap, (int, float)) or cap < 0 or cap > 100:
            errors.append(f"invalid critical cap for {row.get('condition_id')}")
        if row.get("condition_id") == "significant_production_gateway_outage":
            if not isinstance(row.get("threshold_hours"), (int, float)) or row["threshold_hours"] <= 0:
                errors.append("gateway outage threshold is invalid")
        elif not isinstance(row.get("threshold"), (int, float)):
            errors.append(f"invalid critical threshold for {row.get('condition_id')}")

    if errors:
        raise ScoringConfigError("; ".join(errors))


def curves_by_id(config: dict) -> dict:
    return {row["curve_id"]: row for row in config["curves"]}


def kpis_by_id(config: dict) -> dict:
    return {row["kpi_id"]: row for row in config["kpis"]}
