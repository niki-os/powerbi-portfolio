"""Subject scores, not-applicable redistribution, and incomplete bounds."""

from __future__ import annotations

from platform_intelligence.scoring.bounds import weighted_bounds


def score_subjects(kpi_scores: list[dict], config: dict) -> list[dict]:
    subjects = []
    grouped: dict[tuple, list[dict]] = {}
    for row in kpi_scores:
        key = (row["assessment_date"], row["assessment_version"], row["subject_id"])
        grouped.setdefault(key, []).append(row)
    subject_weights = {row["subject_id"]: row["relative_weight"] for row in config["subjects"]}
    total_subject_weight = sum(subject_weights.values())
    for (assessment_date, assessment_version, subject_id), rows in grouped.items():
        subjects.append(
            _score_subject(
                assessment_date,
                assessment_version,
                subject_id,
                rows,
                subject_weights[subject_id],
                total_subject_weight,
                config["configuration_id"],
            )
        )
    return subjects


def _score_subject(assessment_date, assessment_version, subject_id, rows, relative_weight, total_subject_weight, configuration_id):
    applicable = [row for row in rows if row["scoring_eligibility"] != "not_applicable"]
    not_applicable = [row for row in rows if row["scoring_eligibility"] == "not_applicable"]
    scored = [row for row in applicable if row["scoring_eligibility"] == "scored"]
    insufficient = [row for row in applicable if row["scoring_eligibility"] == "insufficient_evidence"]
    unavailable = [row for row in applicable if row["scoring_eligibility"] == "unavailable"]
    original_total = sum(row["relative_kpi_weight"] for row in rows)
    applicable_total = sum(row["relative_kpi_weight"] for row in applicable)
    coverage_weight = 0.0
    coverage_num = 0.0
    for row in rows:
        coverage_weight += row["relative_kpi_weight"]
        coverage_num += row["relative_kpi_weight"] * float(row.get("evidence_coverage") or 0.0)
    weighted_coverage = coverage_num / coverage_weight if coverage_weight else None

    for row in rows:
        row["effective_kpi_weight"] = 0.0
        row["weighted_contribution"] = None
    if applicable_total:
        for row in applicable:
            row["effective_kpi_weight"] = row["relative_kpi_weight"] / applicable_total
            if row["scoring_eligibility"] == "scored" and row["kpi_score"] is not None:
                row["weighted_contribution"] = row["effective_kpi_weight"] * row["kpi_score"]

    status = "complete"
    official = None
    lower = None
    upper = None
    known = None
    explanation = "Equal relative KPI weights."
    if not applicable:
        status = "no_applicable_kpis"
        explanation = "No applicable KPIs. No subject score is assigned."
    else:
        contributions = [
            (row["effective_kpi_weight"], row["kpi_score"], row["scoring_eligibility"])
            for row in applicable
        ]
        lower, upper, known = weighted_bounds(contributions)
        if insufficient or unavailable:
            status = "incomplete"
            explanation = "A required applicable KPI is unresolved. Weight is not redistributed."
        else:
            official = known
            status = "complete"
            if not_applicable:
                explanation = "Not-applicable KPI weight was redistributed among the remaining applicable KPIs."
    return {
        "assessment_date": assessment_date,
        "assessment_version": assessment_version,
        "subject_id": subject_id,
        "official_subject_score": official,
        "assessment_status": status,
        "applicable_kpi_count": len(applicable),
        "scored_kpi_count": len(scored),
        "not_applicable_kpi_count": len(not_applicable),
        "insufficient_kpi_count": len(insufficient),
        "unavailable_kpi_count": len(unavailable),
        "original_relative_weight": relative_weight,
        "effective_relative_weight": relative_weight / total_subject_weight,
        "weighted_evidence_coverage": weighted_coverage,
        "known_score_contribution": known,
        "possible_lower_bound": lower,
        "possible_upper_bound": upper,
        "weight_redistributed": bool(not_applicable) and bool(applicable),
        "scoring_configuration_version": configuration_id,
        "explanation": explanation,
        "original_kpi_weight_total": original_total,
    }
