"""Independent scoring reference. Does not import production scoring functions."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pyarrow.parquet as pq


def load_config(project: Path) -> dict:
    return json.loads((project / "config" / "scoring" / "kinfield-score-1.json").read_text(encoding="utf-8"))


def rows(path: Path) -> list[dict]:
    table = pq.read_table(path)
    if table.num_rows == 0 or table.column_names == ["_empty"]:
        return []
    return table.to_pylist()


def curve_score(value: float, curve: dict) -> float:
    points = curve["points"]
    if value < points[0][0]:
        return float(curve["below_first_point_score"]) if "below_first_point_score" in curve else float(points[0][1])
    if value > points[-1][0]:
        return float(points[-1][1])
    for index in range(len(points) - 1):
        left_x, left_score = points[index]
        right_x, right_score = points[index + 1]
        if left_x <= value <= right_x:
            if right_x == left_x:
                return float(right_score)
            return float(left_score) + ((value - left_x) / (right_x - left_x)) * (float(right_score) - float(left_score))
    return float(points[-1][1])


def eligibility(row: dict) -> str:
    status = row.get("evidence_status")
    if status == "not_applicable":
        return "not_applicable"
    if status == "unavailable":
        return "unavailable"
    if status == "insufficient":
        return "insufficient_evidence"
    if status == "available" and row.get("official_eligible"):
        return "scored"
    if status == "available":
        return "insufficient_evidence"
    return "unavailable"


def expected_kpi_score(row: dict, config: dict) -> dict:
    catalog = {item["kpi_id"]: item for item in config["kpis"]}[row["kpi_id"]]
    curves = {item["curve_id"]: item for item in config["curves"]}
    status = eligibility(row)
    result = {
        "scoring_eligibility": status,
        "scoring_input_value": None,
        "kpi_score": None,
        "curve_id": catalog["curve_id"],
    }
    if status != "scored":
        return result
    partial = row["assessment_date"] == config["partial_month"]["assessment_date"]
    factor = config["partial_month"]["observed_days"] / config["partial_month"]["full_month_days"]
    if catalog.get("special_case") == "active_monthly_users":
        target = catalog["full_month_target"] * (factor if partial else 1)
        scoring_input = float(row["actual_value"]) / target
        result["scoring_input_value"] = scoring_input
        result["kpi_score"] = curve_score(scoring_input, curves[catalog["curve_id"]])
        return result
    if catalog.get("special_case") == "consumption_to_creation_ratio":
        if row.get("denominator") == 0:
            target = catalog["minimum_consumption_target"] * (factor if partial else 1)
            scoring_input = float(row["numerator"]) / target
            result["curve_id"] = catalog["no_creation_curve_id"]
            result["scoring_input_value"] = scoring_input
            result["kpi_score"] = curve_score(scoring_input, curves[catalog["no_creation_curve_id"]])
            return result
        scoring_input = float(row["actual_value"])
        result["scoring_input_value"] = scoring_input
        result["kpi_score"] = curve_score(scoring_input, curves[catalog["curve_id"]])
        return result
    curve = curves[catalog["curve_id"]]
    if catalog.get("partial_month_prorate_points") and partial:
        curve = dict(curve)
        curve["points"] = [[point[0] * factor, point[1]] for point in curve["points"]]
    scoring_input = float(row["actual_value"])
    result["scoring_input_value"] = scoring_input
    result["kpi_score"] = curve_score(scoring_input, curve)
    return result


def expected_subjects(kpi_rows: list[dict], config: dict) -> list[dict]:
    grouped = {}
    for row in kpi_rows:
        grouped.setdefault((row["assessment_date"], row["assessment_version"], row["subject_id"]), []).append(row)
    results = []
    for (assessment_date, assessment_version, subject_id), members in grouped.items():
        applicable = [row for row in members if row["scoring_eligibility"] != "not_applicable"]
        unresolved = [row for row in applicable if row["scoring_eligibility"] != "scored"]
        official = None
        lower = None
        upper = None
        status = "complete"
        if not applicable:
            status = "no_applicable_kpis"
        else:
            total = sum(row["relative_kpi_weight"] for row in applicable)
            lower = 0.0
            upper = 0.0
            known = 0.0
            for row in applicable:
                weight = row["relative_kpi_weight"] / total
                if row["scoring_eligibility"] == "scored":
                    lower += weight * row["kpi_score"]
                    upper += weight * row["kpi_score"]
                    known += weight * row["kpi_score"]
                else:
                    upper += weight * 100.0
            if unresolved:
                status = "incomplete"
            else:
                official = known
        results.append(
            {
                "assessment_date": assessment_date,
                "assessment_version": assessment_version,
                "subject_id": subject_id,
                "official_subject_score": official,
                "assessment_status": status,
                "possible_lower_bound": lower,
                "possible_upper_bound": upper,
            }
        )
    return results


def grade_for(score, config):
    if score is None:
        return None
    for row in config["grades"]:
        if row["maximum_inclusive"]:
            if row["minimum"] <= score <= row["maximum"]:
                return row["grade"]
        elif row["minimum"] <= score < row["maximum"]:
            return row["grade"]
    return "F"


def dt(value):
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def expected_conditions(silver: Path, assessments: list[dict], config: dict) -> list[dict]:
    incidents = rows(silver / "incident.parquet")
    hours = rows(silver / "capacity_hour.parquet")
    intervals = rows(silver / "gateway_interval.parquet")
    access = rows(silver / "access_assignment.parquet")
    extracts = rows(silver / "access_extract.parquet")
    users = rows(silver / "user_snapshot.parquet")
    fabric = rows(silver / "fabric_workspace_snapshot.parquet")
    approved = rows(silver / "approved_external_admin.parquet")
    definitions = {row["condition_id"]: row for row in config["critical_conditions"]}
    results = []
    for assessment in assessments:
        cutoff = dt(assessment.get("evidence_cutoff") or assessment["assessment_date"] + "T23:59:59Z")
        open_count = 0
        for row in incidents:
            if row.get("duplicate_of") or int(row.get("severity") or 0) != 1:
                continue
            opened = dt(row.get("opened_time"))
            resolved = dt(row.get("resolved_time"))
            if opened and opened < cutoff and (resolved is None or resolved >= cutoff):
                open_count += 1
        results.append(_condition(assessment, definitions["open_severity_1_incident"], "triggered" if open_count else "not_triggered", open_count, config))

        month = assessment["assessment_date"][:7]
        rejected = 0.0
        seen = False
        for row in hours:
            stamp = row.get("hour_start") or ""
            if stamp.startswith(month) and stamp[:10] <= assessment["assessment_date"]:
                seen = True
                rejected += float(row.get("rejected_operations") or 0.0)
        status = "unevaluated" if not seen else ("triggered" if rejected > 100 else "not_triggered")
        results.append(_condition(assessment, definitions["excessive_rejected_capacity_operations"], status, rejected if seen else None, config))

        longest = 0.0
        by_gateway = {}
        observed = 0
        for row in intervals:
            stamp = row.get("interval_start") or ""
            if stamp.startswith(month) and stamp[:10] <= assessment["assessment_date"]:
                observed += 1
                by_gateway.setdefault(row["gateway_id"], []).append(row)
        for gateway_rows in by_gateway.values():
            gateway_rows = sorted(gateway_rows, key=lambda item: item["interval_start"])
            start = end = None
            for row in gateway_rows:
                if row.get("state") == "unavailable":
                    start = start or row["interval_start"]
                    end = row["interval_end"]
                elif start:
                    longest = max(longest, (dt(end) - dt(start)).total_seconds() / 3600)
                    start = None
            if start:
                longest = max(longest, (dt(end) - dt(start)).total_seconds() / 3600)
        status = "unevaluated" if not observed else ("triggered" if longest > 12 else "not_triggered")
        results.append(_condition(assessment, definitions["significant_production_gateway_outage"], status, longest if observed else None, config))

        snap_dates = sorted({row["snapshot_date"] for row in fabric if row.get("snapshot_date") and row["snapshot_date"] <= assessment["assessment_date"]})
        user_dates = sorted({row["snapshot_date"] for row in users if row.get("snapshot_date") and row["snapshot_date"] <= assessment["assessment_date"]})
        if not snap_dates or not user_dates:
            results.append(_condition(assessment, definitions["unauthorized_guest_administrator"], "unevaluated", None, config))
            continue
        snap = snap_dates[-1]
        user_snap = user_dates[-1]
        governed = {
            row["workspace_id"]
            for row in fabric
            if row.get("snapshot_date") == snap and row.get("workspace_type") != "Personal" and "Kinfield-Governed" in (row.get("tags") or "")
        }
        extract_ids = {row["workspace_id"] for row in extracts if row.get("snapshot_date") == snap}
        guests = {row["user_id"] for row in users if row.get("snapshot_date") == user_snap and row.get("user_type") == "Guest"}
        approved_pairs = {
            (row["workspace_id"], row["principal_id"])
            for row in approved
            if (row.get("effective_from") or "0000-00-00") <= assessment["assessment_date"]
        }
        triggers = 0
        for row in access:
            if row.get("snapshot_date") != snap or row.get("evidence") != "workspace_access" or row.get("access_right") != "Admin":
                continue
            if row.get("principal_id") in guests and row["workspace_id"] in governed and (row["workspace_id"], row["principal_id"]) not in approved_pairs:
                triggers += 1
        missing = [workspace_id for workspace_id in governed if workspace_id not in extract_ids]
        if triggers:
            status = "triggered"
        elif missing:
            status = "unevaluated"
        else:
            status = "not_triggered"
        results.append(_condition(assessment, definitions["unauthorized_guest_administrator"], status, triggers, config))
    return results


def _condition(assessment, definition, status, observed, config):
    return {
        "condition_id": definition["condition_id"],
        "assessment_date": assessment["assessment_date"],
        "assessment_version": assessment["assessment_version"],
        "trigger_status": status,
        "observed_value": observed,
        "applicable_cap": definition["cap"],
        "scoring_configuration_version": config["configuration_id"],
    }


def expected_platforms(subjects: list[dict], conditions: list[dict], config: dict) -> list[dict]:
    grouped = {}
    for row in subjects:
        grouped.setdefault((row["assessment_date"], row["assessment_version"]), []).append(row)
    condition_groups = {}
    for row in conditions:
        condition_groups.setdefault((row["assessment_date"], row["assessment_version"]), []).append(row)
    results = []
    weight = 1 / 6
    for key, members in grouped.items():
        complete = all(row["assessment_status"] == "complete" and row["official_subject_score"] is not None for row in members) and len(members) == 6
        triggered = [row for row in condition_groups.get(key, []) if row["trigger_status"] == "triggered"]
        unevaluated = [row for row in condition_groups.get(key, []) if row["trigger_status"] == "unevaluated"]
        cap = min((row["applicable_cap"] for row in triggered), default=None)
        uncapped = None
        official = None
        grade = None
        lower = 0.0
        upper = 0.0
        for row in members:
            if row["assessment_status"] == "complete":
                lower += weight * row["official_subject_score"]
                upper += weight * row["official_subject_score"]
            else:
                lower += weight * (row["possible_lower_bound"] if row["possible_lower_bound"] is not None else 0.0)
                upper += weight * (row["possible_upper_bound"] if row["possible_upper_bound"] is not None else 100.0)
        if complete:
            uncapped = lower
            if not unevaluated:
                official = uncapped if cap is None or uncapped <= cap else cap
                grade = grade_for(official, config)
                lower = official
                upper = official
        elif not unevaluated and cap is not None:
            lower = lower if lower <= cap else cap
            upper = upper if upper <= cap else cap
        results.append(
            {
                "assessment_date": key[0],
                "assessment_version": key[1],
                "uncapped_platform_score": uncapped,
                "official_platform_score": official,
                "official_grade": grade,
                "applicable_critical_cap": cap,
                "possible_lower_bound": None if official is not None else lower,
                "possible_upper_bound": None if official is not None else upper,
            }
        )
    return results
