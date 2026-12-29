"""Score eligible KPI actuals from Gold. Does not recalculate actuals."""

from __future__ import annotations

from platform_intelligence.scoring.config import curves_by_id, kpis_by_id
from platform_intelligence.scoring.curves import CurveError, interpolate, prorate_count_curve
from platform_intelligence.scoring.eligibility import scoring_eligibility


def _partial(config: dict, assessment_date: str) -> bool:
    return assessment_date == config["partial_month"]["assessment_date"]


def _partial_factor(config: dict) -> float:
    partial = config["partial_month"]
    return partial["observed_days"] / partial["full_month_days"]


def score_kpi(row: dict, config: dict) -> dict:
    catalog = kpis_by_id(config)[row["kpi_id"]]
    curves = curves_by_id(config)
    eligibility = scoring_eligibility(row)
    result = {
        "assessment_date": row["assessment_date"],
        "assessment_version": row["assessment_version"],
        "kpi_id": row["kpi_id"],
        "subject_id": catalog["subject_id"],
        "actual_value": row.get("actual_value"),
        "actual_unit": row.get("unit"),
        "numerator": row.get("numerator"),
        "denominator": row.get("denominator"),
        "evidence_status": row.get("evidence_status"),
        "evidence_coverage": row.get("evidence_coverage"),
        "official_eligible": row.get("official_eligible"),
        "scoring_eligibility": eligibility,
        "scoring_input_value": None,
        "curve_id": catalog["curve_id"],
        "kpi_score": None,
        "relative_kpi_weight": catalog["relative_weight"],
        "effective_kpi_weight": None,
        "weighted_contribution": None,
        "scoring_configuration_version": config["configuration_id"],
        "scoring_explanation": None,
        "full_month_target": None,
        "applicable_target": None,
        "target_attainment": None,
        "display_status": None,
        "estimated_unused_cost": row.get("numerator") if row["kpi_id"] == "unused_capacity_cost" else None,
        "evidence_cutoff": row.get("evidence_cutoff"),
        "restatement_reason": row.get("restatement_reason"),
        "supersedes": row.get("supersedes"),
    }
    if eligibility != "scored":
        result["scoring_explanation"] = {
            "not_applicable": "Not applicable. No score is assigned.",
            "insufficient_evidence": "Insufficient evidence. The observed actual is not scored.",
            "unavailable": "Unavailable. Missing evidence is not scored as zero.",
        }[eligibility]
        return result

    try:
        scoring_input, curve, explanation, extras = _scoring_input(row, catalog, curves, config)
    except CurveError as exc:
        result["scoring_eligibility"] = "unavailable"
        result["scoring_explanation"] = str(exc)
        return result
    score = interpolate(scoring_input, curve)
    result.update(extras)
    result["scoring_input_value"] = scoring_input
    result["curve_id"] = curve["curve_id"]
    result["kpi_score"] = score
    result["scoring_explanation"] = explanation
    return result


def _scoring_input(row: dict, catalog: dict, curves: dict, config: dict) -> tuple[float, dict, str, dict]:
    special = catalog.get("special_case")
    extras = {
        "full_month_target": None,
        "applicable_target": None,
        "target_attainment": None,
        "display_status": None,
    }
    if special == "active_monthly_users":
        actual = row.get("actual_value")
        if actual is None:
            raise CurveError("active-user actual is missing")
        full_target = float(catalog["full_month_target"])
        applicable = full_target * _partial_factor(config) if _partial(config, row["assessment_date"]) else full_target
        attainment = float(actual) / applicable
        extras.update(
            {
                "full_month_target": full_target,
                "applicable_target": applicable,
                "target_attainment": attainment,
            }
        )
        return attainment, curves[catalog["curve_id"]], "Active users divided by the applicable monthly target.", extras

    if special == "consumption_to_creation_ratio":
        creates = row.get("denominator")
        views = row.get("numerator")
        if creates is None or views is None:
            raise CurveError("consumption or creation count is missing")
        if creates == 0 and views == 0:
            raise CurveError("zero consumption and creation should be not applicable")
        if creates == 0:
            full_target = float(catalog["minimum_consumption_target"])
            applicable = full_target * _partial_factor(config) if _partial(config, row["assessment_date"]) else full_target
            attainment = float(views) / applicable
            extras.update(
                {
                    "full_month_target": full_target,
                    "applicable_target": applicable,
                    "target_attainment": attainment,
                    "display_status": "No creation",
                }
            )
            return (
                attainment,
                curves[catalog["no_creation_curve_id"]],
                "No creation. The ratio is undefined. Views are scored against the minimum consumption target.",
                extras,
            )
        actual = row.get("actual_value")
        if actual is None:
            raise CurveError("consumption-to-creation ratio is missing")
        return float(actual), curves[catalog["curve_id"]], "Views per create scored on the higher-is-better plateau curve.", extras

    actual = row.get("actual_value")
    if actual is None:
        raise CurveError("eligible actual is missing")
    curve = curves[catalog["curve_id"]]
    if catalog.get("partial_month_prorate_points") and _partial(config, row["assessment_date"]):
        partial = config["partial_month"]
        curve = prorate_count_curve(curve, partial["observed_days"], partial["full_month_days"])
        return float(actual), curve, "Incident count scored on the partial-month prorated curve. The actual count is unchanged.", extras
    if row["kpi_id"] == "unused_capacity_cost":
        return float(actual), curve, "Estimated unused-cost percentage is the scoring input. Demonstration dollars are preserved separately.", extras
    return float(actual), curve, f"Scored with {curve['curve_id']}.", extras


def score_kpis(rows: list[dict], config: dict) -> list[dict]:
    return [score_kpi(row, config) for row in rows]
