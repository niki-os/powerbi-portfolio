"""Platform scores, grade assignment, and critical caps."""

from __future__ import annotations


def grade_for(score: float | None, config: dict) -> str | None:
    if score is None:
        return None
    for row in config["grades"]:
        minimum = row["minimum"]
        maximum = row["maximum"]
        if row.get("maximum_inclusive"):
            if minimum <= score <= maximum:
                return row["grade"]
        elif minimum <= score < maximum:
            return row["grade"]
    if score < config["grades"][-1]["maximum"]:
        return "F"
    return None


def apply_cap(score: float | None, cap: float | None) -> float | None:
    if score is None:
        return None
    if cap is None:
        return score
    return score if score <= cap else cap


def score_platforms(subjects: list[dict], conditions: list[dict], config: dict) -> list[dict]:
    grouped: dict[tuple, list[dict]] = {}
    for row in subjects:
        grouped.setdefault((row["assessment_date"], row["assessment_version"]), []).append(row)
    condition_groups: dict[tuple, list[dict]] = {}
    for row in conditions:
        condition_groups.setdefault((row["assessment_date"], row["assessment_version"]), []).append(row)
    results = []
    for key, subject_rows in grouped.items():
        results.append(_score_platform(subject_rows, condition_groups.get(key, []), config))
    return results


def _score_platform(subjects: list[dict], conditions: list[dict], config: dict) -> dict:
    assessment_date = subjects[0]["assessment_date"]
    assessment_version = subjects[0]["assessment_version"]
    official_subjects = [row for row in subjects if row["assessment_status"] == "complete" and row["official_subject_score"] is not None]
    incomplete_subjects = [row for row in subjects if row["assessment_status"] != "complete"]
    triggered = [row for row in conditions if row["trigger_status"] == "triggered"]
    unevaluated = [row for row in conditions if row["trigger_status"] == "unevaluated"]
    confirmed_cap = min((row["applicable_cap"] for row in triggered), default=None)
    coverage_weight = sum(row["original_relative_weight"] for row in subjects)
    weighted_coverage = (
        sum(row["original_relative_weight"] * float(row.get("weighted_evidence_coverage") or 0.0) for row in subjects) / coverage_weight
        if coverage_weight
        else None
    )
    applicable_kpis = sum(row["applicable_kpi_count"] for row in subjects)
    scored_kpis = sum(row["scored_kpi_count"] for row in subjects)

    uncapped = None
    lower = 0.0
    upper = 0.0
    known = 0.0
    for row in subjects:
        weight = row["effective_relative_weight"]
        if row["assessment_status"] == "complete" and row["official_subject_score"] is not None:
            lower += weight * row["official_subject_score"]
            upper += weight * row["official_subject_score"]
            known += weight * row["official_subject_score"]
        elif row["possible_lower_bound"] is None or row["possible_upper_bound"] is None:
            lower += weight * 0.0
            upper += weight * 100.0
        else:
            lower += weight * row["possible_lower_bound"]
            upper += weight * row["possible_upper_bound"]
            known += weight * float(row.get("known_score_contribution") or 0.0)

    complete_subjects = len(official_subjects) == 6 and not incomplete_subjects
    if complete_subjects:
        uncapped = known
        lower = uncapped
        upper = uncapped

    cap_evidence_complete = not unevaluated
    capped_lower = apply_cap(lower, confirmed_cap) if confirmed_cap is not None else lower
    capped_upper = apply_cap(upper, confirmed_cap) if confirmed_cap is not None else upper
    if not cap_evidence_complete:
        published_lower = lower
        published_upper = upper
    else:
        published_lower = capped_lower
        published_upper = capped_upper

    official = None
    grade = None
    completeness = "incomplete"
    if complete_subjects and cap_evidence_complete:
        official = apply_cap(uncapped, confirmed_cap)
        grade = grade_for(official, config)
        completeness = "complete"
        published_lower = official
        published_upper = official

    reduction = None
    if official is not None and uncapped is not None:
        reduction = uncapped - official
    elif confirmed_cap is not None and uncapped is not None and uncapped > confirmed_cap:
        reduction = uncapped - confirmed_cap

    return {
        "assessment_date": assessment_date,
        "assessment_version": assessment_version,
        "uncapped_platform_score": uncapped if complete_subjects else None,
        "official_platform_score": official,
        "official_grade": grade,
        "applicable_critical_cap": confirmed_cap,
        "score_reduction_from_cap": reduction,
        "assessment_completeness": completeness,
        "weighted_evidence_coverage": weighted_coverage,
        "applicable_kpi_count": applicable_kpis,
        "scored_kpi_count": scored_kpis,
        "possible_lower_bound": None if completeness == "complete" else published_lower,
        "possible_upper_bound": None if completeness == "complete" else published_upper,
        "uncapped_possible_lower_bound": None if complete_subjects else lower,
        "uncapped_possible_upper_bound": None if complete_subjects else upper,
        "critical_evidence_complete": cap_evidence_complete,
        "confirmed_critical_conditions": ",".join(row["condition_id"] for row in triggered),
        "unevaluated_critical_conditions": ",".join(row["condition_id"] for row in unevaluated),
        "subject_contributions": {
            row["subject_id"]: row["official_subject_score"] for row in subjects
        },
        "scoring_configuration_version": config["configuration_id"],
        "bounds_are_official_score": False,
        "display_official_score": None if official is None else round(official, 1),
    }
