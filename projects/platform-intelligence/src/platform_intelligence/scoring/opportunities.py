"""Improvement opportunities. Independent scenarios are not summed."""

from __future__ import annotations

from platform_intelligence.scoring.config import kpis_by_id
from platform_intelligence.scoring.platform_scores import apply_cap


def improvement_opportunities(kpi_scores: list[dict], subjects: list[dict], platforms: list[dict], conditions: list[dict], contributions: list[dict], config: dict) -> list[dict]:
    catalog = kpis_by_id(config)
    subject_index = {(row["assessment_date"], row["assessment_version"], row["subject_id"]): row for row in subjects}
    platform_index = {(row["assessment_date"], row["assessment_version"]): row for row in platforms}
    contrib_index: dict[tuple, list[str]] = {}
    for row in contributions:
        key = (row["assessment_date"], row["assessment_version"], row["kpi_id"])
        contrib_index.setdefault(key, []).append(str(row.get("entity_id")))
    rows = []
    for kpi in kpi_scores:
        if kpi["scoring_eligibility"] != "scored" or kpi["kpi_score"] is None:
            continue
        meta = catalog[kpi["kpi_id"]]
        subject = subject_index[(kpi["assessment_date"], kpi["assessment_version"], kpi["subject_id"])]
        platform = platform_index[(kpi["assessment_date"], kpi["assessment_version"])]
        target_score = float(meta["target_score"])
        kpi_gain = max(0.0, target_score - kpi["kpi_score"])
        subject_gain = (kpi.get("effective_kpi_weight") or 0.0) * kpi_gain
        platform_gain = (subject.get("effective_relative_weight") or 0.0) * subject_gain
        current_uncapped = platform.get("uncapped_platform_score")
        current_official = platform.get("official_platform_score")
        cap = platform.get("applicable_critical_cap")
        achievable = None
        cap_limits = False
        if current_uncapped is not None:
            improved_uncapped = current_uncapped + platform_gain
            improved_official = apply_cap(improved_uncapped, cap) if platform.get("critical_evidence_complete") else None
            if current_official is not None and improved_official is not None:
                achievable = max(0.0, improved_official - current_official)
                cap_limits = platform_gain > 0 and achievable + 1e-12 < platform_gain
        entities = ",".join(contrib_index.get((kpi["assessment_date"], kpi["assessment_version"], kpi["kpi_id"]), [])[:12])
        rows.append(
            {
                "opportunity_id": f"{kpi['assessment_date']}|{kpi['assessment_version']}|{kpi['kpi_id']}|kpi",
                "scenario_kind": "kpi_improvement",
                "assessment_date": kpi["assessment_date"],
                "assessment_version": kpi["assessment_version"],
                "kpi_id": kpi["kpi_id"],
                "subject_id": kpi["subject_id"],
                "condition_id": None,
                "current_actual": kpi["actual_value"],
                "current_kpi_score": kpi["kpi_score"],
                "target_actual": _target_actual(kpi, meta),
                "target_score": target_score,
                "potential_kpi_score_improvement": kpi_gain,
                "effective_kpi_weight": kpi.get("effective_kpi_weight"),
                "potential_subject_score_improvement": subject_gain,
                "effective_subject_weight": subject.get("effective_relative_weight"),
                "potential_uncapped_platform_improvement": platform_gain,
                "potential_official_platform_improvement": achievable,
                "critical_cap_limits_official_gain": cap_limits,
                "reason_code": meta["reason_code"],
                "action_category": meta["action_category"],
                "contributing_entities": entities,
                "evidence_status": kpi["evidence_status"],
                "scoring_configuration_version": config["configuration_id"],
                "explanation": "Independent scenario. Improving this KPI does not resolve a critical condition.",
            }
        )
    for condition in conditions:
        if condition["trigger_status"] != "triggered":
            continue
        platform = platform_index[(condition["assessment_date"], condition["assessment_version"])]
        remaining = [
            row
            for row in conditions
            if row["assessment_date"] == condition["assessment_date"]
            and row["assessment_version"] == condition["assessment_version"]
            and row["trigger_status"] == "triggered"
            and row["condition_id"] != condition["condition_id"]
        ]
        remaining_cap = min((row["applicable_cap"] for row in remaining), default=None)
        uncapped = platform.get("uncapped_platform_score")
        official = platform.get("official_platform_score")
        achievable = None
        if uncapped is not None and official is not None:
            new_official = apply_cap(uncapped, remaining_cap)
            achievable = max(0.0, new_official - official)
        rows.append(
            {
                "opportunity_id": f"{condition['assessment_date']}|{condition['assessment_version']}|{condition['condition_id']}|critical",
                "scenario_kind": "critical_condition_remediation",
                "assessment_date": condition["assessment_date"],
                "assessment_version": condition["assessment_version"],
                "kpi_id": None,
                "subject_id": None,
                "condition_id": condition["condition_id"],
                "current_actual": condition.get("observed_value"),
                "current_kpi_score": None,
                "target_actual": None,
                "target_score": None,
                "potential_kpi_score_improvement": None,
                "effective_kpi_weight": None,
                "potential_subject_score_improvement": None,
                "effective_subject_weight": None,
                "potential_uncapped_platform_improvement": 0.0,
                "potential_official_platform_improvement": achievable,
                "critical_cap_limits_official_gain": bool(remaining),
                "reason_code": condition["condition_id"],
                "action_category": "Remediate the confirmed critical condition",
                "contributing_entities": condition.get("contributing_entities"),
                "evidence_status": condition.get("evidence_sufficiency"),
                "scoring_configuration_version": config["configuration_id"],
                "explanation": "Critical-condition remediation is a separate scenario. KPI improvement does not clear this cap.",
            }
        )
    return rows


def _target_actual(kpi: dict, meta: dict):
    if kpi["kpi_id"] == "active_monthly_users":
        return kpi.get("applicable_target")
    if kpi["kpi_id"] == "consumption_to_creation_ratio" and kpi.get("display_status") == "No creation":
        return kpi.get("applicable_target")
    if meta.get("direction") == "target_range":
        low, high = meta["target_range"]
        actual = kpi.get("actual_value")
        if actual is None:
            return meta.get("target_actual")
        if actual < low:
            return low
        if actual > high:
            return high
        return actual
    return meta.get("target_actual")
