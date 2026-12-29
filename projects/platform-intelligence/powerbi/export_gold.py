"""Export authoritative Gold tables to Power BI sample-data CSVs."""

from __future__ import annotations

import csv
import hashlib
import json
from datetime import date
from pathlib import Path

import pyarrow.parquet as pq

PROJECT = Path(__file__).resolve().parents[1]
PLACEHOLDER = "C:/path/to/powerbi-portfolio/projects/platform-intelligence/sample-data/"


def _rows(path: Path) -> list[dict]:
    table = pq.read_table(path)
    if table.num_rows == 0 or table.column_names == ["_empty"]:
        return []
    return table.to_pylist()


def _key(assessment_date: str, assessment_version: str) -> str:
    return f"{assessment_date}|{assessment_version}"


def _write_csv(path: Path, rows: list[dict], columns: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({column: "" if row.get(column) is None else row.get(column) for column in columns})


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    digest.update(path.read_bytes())
    return digest.hexdigest()


def export(analytics_dir: Path, export_dir: Path) -> dict:
    gold = analytics_dir / "gold"
    config = json.loads((PROJECT / "config" / "scoring" / "kinfield-score-1.json").read_text(encoding="utf-8"))
    analytics = json.loads((PROJECT / "config" / "analytics.json").read_text(encoding="utf-8"))
    export_dir.mkdir(parents=True, exist_ok=True)

    assessments = _rows(gold / "DimAssessment.parquet")
    restated_dates = {row["assessment_date"] for row in assessments if row["assessment_version"] != analytics["assessment_version"]}
    assessment_rows = []
    for index, row in enumerate(sorted(assessments, key=lambda item: (item["assessment_date"], item["assessment_version"])), start=1):
        day = date.fromisoformat(row["assessment_date"])
        restated = row["assessment_version"] != analytics["assessment_version"]
        assessment_rows.append(
            {
                "Assessment Key": _key(row["assessment_date"], row["assessment_version"]),
                "Assessment Date": row["assessment_date"],
                "Assessment Period": day.strftime("%B %Y") if not row.get("partial_month") else "December 2026 month to date",
                "Assessment Version": row["assessment_version"],
                "Is Restated": restated,
                "Evidence Generation Version": row.get("evidence_generation_version"),
                "Evidence Cutoff": row.get("evidence_cutoff"),
                "Observation Start": day.replace(day=1).isoformat(),
                "Observation End": row["assessment_date"],
                "Is Partial Month": bool(row.get("partial_month")),
                "Publication Time": row.get("publication_time"),
                "Restatement Reason": row.get("restatement_reason"),
                "Supersedes": row.get("supersedes"),
                "Scoring Configuration": config["configuration_id"],
                "Display Label": f"{row['assessment_date']} {'restated' if restated else 'original'}",
                "Is Latest Official": row["assessment_date"] == "2026-12-15" and not restated,
                "Is Default Trend": restated or row["assessment_date"] not in restated_dates,
                "Is Default Assessment": row["assessment_date"] == "2026-12-15" and not restated,
                "Assessment Sort": index,
            }
        )

    kpi_meta = {row["kpi_id"]: row for row in config["kpis"]}
    curves = {row["curve_id"]: row for row in config["curves"]}
    subjects = {row["subject_id"]: row["subject_name"] for row in config["subjects"]}
    kpi_rows = []
    for index, row in enumerate(config["kpis"], start=1):
        curve = curves[row["curve_id"]]
        kpi_rows.append(
            {
                "KPI Key": row["kpi_id"],
                "KPI": row["kpi_id"].replace("_", " ").title(),
                "Subject Key": row["subject_id"],
                "Subject": subjects[row["subject_id"]],
                "Unit": row["unit"],
                "Direction": row["direction"],
                "Curve Id": row["curve_id"],
                "No Creation Curve Id": row.get("no_creation_curve_id"),
                "Special Case": row.get("special_case"),
                "Target Actual": row.get("target_actual"),
                "Target Score": row.get("target_score"),
                "Full Month Target": row.get("full_month_target"),
                "Minimum Consumption Target": row.get("minimum_consumption_target"),
                "Partial Month Prorate": bool(row.get("partial_month_prorate_points")),
                "Below First Point Score": curve.get("below_first_point_score"),
                "Action Category": row.get("action_category"),
                "KPI Sort": index,
            }
        )

    dates = []
    for row in _rows(gold / "DimDate.parquet"):
        day = date.fromisoformat(row["date"])
        dates.append(
            {
                "Date": row["date"],
                "Year": day.year,
                "Quarter Number": (day.month - 1) // 3 + 1,
                "Quarter": f"Q{(day.month - 1) // 3 + 1}",
                "Month Number": day.month,
                "Month Name": day.strftime("%B"),
                "Year Month": day.strftime("%b %Y"),
                "Year Month Sort": day.year * 100 + day.month,
                "Day": day.day,
            }
        )

    def assessment_fact(rows: list[dict], extra: dict | None = None) -> list[dict]:
        output = []
        for row in rows:
            item = dict(row)
            item["Assessment Key"] = _key(row["assessment_date"], row["assessment_version"])
            if extra:
                item.update(extra)
            output.append(item)
        return output

    workspaces = {row["workspace_id"]: row.get("workspace_name") for row in _rows(gold / "DimWorkspace.parquet")}
    content = {row["report_id"]: row.get("report_name") for row in _rows(gold / "DimContent.parquet")}
    models = {row["model_id"]: row.get("model_name") for row in _rows(gold / "DimSemanticModel.parquet")}
    users = {row["user_id"]: row.get("display_name") for row in _rows(gold / "DimUser.parquet")}
    capacities = {row["capacity_id"]: row.get("capacity_name") for row in _rows(gold / "DimCapacity.parquet")}
    gateways = {row["gateway_id"]: row.get("gateway_name") for row in _rows(gold / "DimGateway.parquet")}

    contributions = []
    for row in _rows(gold / "FactKPIContribution.parquet"):
        entity_id = row.get("entity_id")
        contributions.append(
            {
                "Assessment Key": _key(row["assessment_date"], row["assessment_version"]),
                "KPI Key": row["kpi_id"],
                "Entity Id": entity_id,
                "Entity Type": row.get("entity_type"),
                "Entity Name": workspaces.get(entity_id) or content.get(entity_id) or models.get(entity_id) or users.get(entity_id) or capacities.get(entity_id) or gateways.get(entity_id) or entity_id,
                "Contribution Role": row.get("contribution_role"),
                "Reason Code": row.get("reason_code"),
            }
        )

    curve_points = []
    for row in _rows(gold / "FactScoringCurvePoint.parquet"):
        curve_points.append(row)
    partial = config["partial_month"]
    factor = partial["observed_days"] / partial["full_month_days"]
    for row in list(curve_points):
        if row["curve_id"] == "incident_frequency":
            curve_points.append(
                {
                    "configuration_id": row["configuration_id"],
                    "curve_id": "incident_frequency_partial",
                    "input_value": row["input_value"] * factor,
                    "point_order": row["point_order"],
                    "score": row["score"],
                }
            )

    tables = {
        "DimDate": (dates, ["Date", "Year", "Quarter Number", "Quarter", "Month Number", "Month Name", "Year Month", "Year Month Sort", "Day"]),
        "DimAssessment": (
            assessment_rows,
            [
                "Assessment Key",
                "Assessment Date",
                "Assessment Period",
                "Assessment Version",
                "Is Restated",
                "Evidence Generation Version",
                "Evidence Cutoff",
                "Observation Start",
                "Observation End",
                "Is Partial Month",
                "Publication Time",
                "Restatement Reason",
                "Supersedes",
                "Scoring Configuration",
                "Display Label",
                "Is Latest Official",
                "Is Default Trend",
                "Is Default Assessment",
                "Assessment Sort",
            ],
        ),
        "DimSubject": (
            [{"Subject Key": row["subject_id"], "Subject": row["subject_name"], "Subject Sort": index} for index, row in enumerate(config["subjects"], start=1)],
            ["Subject Key", "Subject", "Subject Sort"],
        ),
        "DimKPI": (kpi_rows, list(kpi_rows[0].keys())),
        "DimWorkspace": (
            [
                {
                    "Workspace Key": row["workspace_id"],
                    "Workspace": row.get("workspace_name"),
                    "Workspace Type": row.get("workspace_type"),
                    "State": row.get("state"),
                    "Capacity Key": row.get("capacity_id"),
                }
                for row in _rows(gold / "DimWorkspace.parquet")
            ],
            ["Workspace Key", "Workspace", "Workspace Type", "State", "Capacity Key"],
        ),
        "DimContent": (
            [
                {
                    "Content Key": row["report_id"],
                    "Content": row.get("report_name"),
                    "Workspace Key": row.get("workspace_id"),
                    "Model Key": row.get("dataset_id"),
                    "Endorsement": row.get("endorsement"),
                }
                for row in _rows(gold / "DimContent.parquet")
            ],
            ["Content Key", "Content", "Workspace Key", "Model Key", "Endorsement"],
        ),
        "DimSemanticModel": (
            [
                {
                    "Model Key": row["model_id"],
                    "Semantic Model": row.get("model_name"),
                    "Workspace Key": row.get("workspace_id"),
                    "Gateway Key": row.get("gateway_id"),
                }
                for row in _rows(gold / "DimSemanticModel.parquet")
            ],
            ["Model Key", "Semantic Model", "Workspace Key", "Gateway Key"],
        ),
        "DimUser": (
            [
                {
                    "User Key": row["user_id"],
                    "User": row.get("display_name"),
                    "User Type": row.get("user_type"),
                    "Account Enabled": row.get("account_enabled"),
                }
                for row in _rows(gold / "DimUser.parquet")
            ],
            ["User Key", "User", "User Type", "Account Enabled"],
        ),
        "DimCapacity": (
            [{"Capacity Key": row["capacity_id"], "Capacity": row.get("capacity_name"), "SKU": row.get("sku"), "State": row.get("state")} for row in _rows(gold / "DimCapacity.parquet")],
            ["Capacity Key", "Capacity", "SKU", "State"],
        ),
        "DimGateway": (
            [{"Gateway Key": row["gateway_id"], "Gateway": row.get("gateway_name"), "Status": row.get("gateway_status")} for row in _rows(gold / "DimGateway.parquet")],
            ["Gateway Key", "Gateway", "Status"],
        ),
        "DimCriticalCondition": (
            [
                {
                    "Condition Key": row["condition_id"],
                    "Condition": row["name"],
                    "Cap": row["cap"],
                    "Threshold": row.get("threshold"),
                    "Scope": row.get("scope"),
                }
                for row in _rows(gold / "DimCriticalCondition.parquet")
            ],
            ["Condition Key", "Condition", "Cap", "Threshold", "Scope"],
        ),
        "DimScoringCurve": (
            [
                {
                    "Curve Id": row["curve_id"],
                    "Direction": row["direction"],
                    "Input Unit": row["input_unit"],
                    "Configuration Id": row["configuration_id"],
                    "Below First Point Score": curves.get(row["curve_id"], {}).get("below_first_point_score"),
                }
                for row in _rows(gold / "DimScoringCurve.parquet")
            ]
            + [
                {
                    "Curve Id": "incident_frequency_partial",
                    "Direction": "lower_is_better",
                    "Input Unit": "count",
                    "Configuration Id": config["configuration_id"],
                    "Below First Point Score": None,
                }
            ],
            ["Curve Id", "Direction", "Input Unit", "Configuration Id", "Below First Point Score"],
        ),
        "FactScoringCurvePoint": (
            [
                {
                    "Curve Id": row["curve_id"],
                    "Point Order": row["point_order"],
                    "Input Value": row["input_value"],
                    "Score": row["score"],
                    "Configuration Id": row["configuration_id"],
                }
                for row in curve_points
            ],
            ["Curve Id", "Point Order", "Input Value", "Score", "Configuration Id"],
        ),
        "DimGradeBoundary": (
            [
                {
                    "Grade": row["grade"],
                    "Minimum": row["minimum"],
                    "Maximum": row["maximum"],
                    "Maximum Inclusive": row["maximum_inclusive"],
                }
                for row in _rows(gold / "DimGradeBoundary.parquet")
            ],
            ["Grade", "Minimum", "Maximum", "Maximum Inclusive"],
        ),
        "DimSubjectWeight": (
            [{"Subject Key": row["subject_id"], "Relative Weight": row["relative_weight"], "Configuration Id": row["configuration_id"]} for row in _rows(gold / "DimSubjectWeight.parquet")],
            ["Subject Key", "Relative Weight", "Configuration Id"],
        ),
        "DimKPIWeight": (
            [
                {
                    "KPI Key": row["kpi_id"],
                    "Subject Key": row["subject_id"],
                    "Relative Weight": row["relative_weight"],
                    "Direction": row["direction"],
                    "Curve Id": row["curve_id"],
                    "Configuration Id": row["configuration_id"],
                }
                for row in _rows(gold / "DimKPIWeight.parquet")
            ],
            ["KPI Key", "Subject Key", "Relative Weight", "Direction", "Curve Id", "Configuration Id"],
        ),
        "FactAssessmentKPI": (
            [
                {
                    "Assessment Key": _key(row["assessment_date"], row["assessment_version"]),
                    "KPI Key": row["kpi_id"],
                    "Actual Value": row.get("actual_value"),
                    "Unit": row.get("unit"),
                    "Numerator": row.get("numerator"),
                    "Denominator": row.get("denominator"),
                    "Evidence Status": row.get("evidence_status"),
                    "Evidence Coverage": row.get("evidence_coverage"),
                    "Official Eligible": row.get("official_eligible"),
                    "Explanation": row.get("explanation"),
                }
                for row in _rows(gold / "FactAssessmentKPI.parquet")
            ],
            ["Assessment Key", "KPI Key", "Actual Value", "Unit", "Numerator", "Denominator", "Evidence Status", "Evidence Coverage", "Official Eligible", "Explanation"],
        ),
        "FactAssessmentKPIScore": (
            [
                {
                    "Assessment Key": _key(row["assessment_date"], row["assessment_version"]),
                    "KPI Key": row["kpi_id"],
                    "Subject Key": row["subject_id"],
                    "Actual Value": row.get("actual_value"),
                    "KPI Score": row.get("kpi_score"),
                    "Scoring Eligibility": row.get("scoring_eligibility"),
                    "Scoring Input Value": row.get("scoring_input_value"),
                    "Curve Id": row.get("curve_id"),
                    "Effective KPI Weight": row.get("effective_kpi_weight"),
                    "Weighted Contribution": row.get("weighted_contribution"),
                    "Applicable Target": row.get("applicable_target"),
                    "Display Status": row.get("display_status"),
                    "Estimated Unused Cost": row.get("estimated_unused_cost"),
                    "Scoring Configuration": row.get("scoring_configuration_version"),
                }
                for row in _rows(gold / "FactAssessmentKPIScore.parquet")
            ],
            [
                "Assessment Key",
                "KPI Key",
                "Subject Key",
                "Actual Value",
                "KPI Score",
                "Scoring Eligibility",
                "Scoring Input Value",
                "Curve Id",
                "Effective KPI Weight",
                "Weighted Contribution",
                "Applicable Target",
                "Display Status",
                "Estimated Unused Cost",
                "Scoring Configuration",
            ],
        ),
        "FactAssessmentSubject": (
            [
                {
                    "Assessment Key": _key(row["assessment_date"], row["assessment_version"]),
                    "Subject Key": row["subject_id"],
                    "Official Subject Score": row.get("official_subject_score"),
                    "Assessment Status": row.get("assessment_status"),
                    "Applicable KPI Count": row.get("applicable_kpi_count"),
                    "Scored KPI Count": row.get("scored_kpi_count"),
                    "Not Applicable KPI Count": row.get("not_applicable_kpi_count"),
                    "Insufficient KPI Count": row.get("insufficient_kpi_count"),
                    "Unavailable KPI Count": row.get("unavailable_kpi_count"),
                    "Weighted Evidence Coverage": row.get("weighted_evidence_coverage"),
                    "Possible Lower Bound": row.get("possible_lower_bound"),
                    "Possible Upper Bound": row.get("possible_upper_bound"),
                    "Effective Relative Weight": row.get("effective_relative_weight"),
                }
                for row in _rows(gold / "FactAssessmentSubject.parquet")
            ],
            [
                "Assessment Key",
                "Subject Key",
                "Official Subject Score",
                "Assessment Status",
                "Applicable KPI Count",
                "Scored KPI Count",
                "Not Applicable KPI Count",
                "Insufficient KPI Count",
                "Unavailable KPI Count",
                "Weighted Evidence Coverage",
                "Possible Lower Bound",
                "Possible Upper Bound",
                "Effective Relative Weight",
            ],
        ),
        "FactAssessmentPlatform": (
            [
                {
                    "Assessment Key": _key(row["assessment_date"], row["assessment_version"]),
                    "Official Platform Score": row.get("official_platform_score"),
                    "Uncapped Platform Score": row.get("uncapped_platform_score"),
                    "Official Grade": row.get("official_grade"),
                    "Applicable Critical Cap": row.get("applicable_critical_cap"),
                    "Score Reduction From Cap": row.get("score_reduction_from_cap"),
                    "Assessment Completeness": row.get("assessment_completeness"),
                    "Weighted Evidence Coverage": row.get("weighted_evidence_coverage"),
                    "Applicable KPI Count": row.get("applicable_kpi_count"),
                    "Scored KPI Count": row.get("scored_kpi_count"),
                    "Possible Lower Bound": row.get("possible_lower_bound"),
                    "Possible Upper Bound": row.get("possible_upper_bound"),
                    "Confirmed Critical Conditions": row.get("confirmed_critical_conditions"),
                    "Unevaluated Critical Conditions": row.get("unevaluated_critical_conditions"),
                }
                for row in _rows(gold / "FactAssessmentPlatform.parquet")
            ],
            [
                "Assessment Key",
                "Official Platform Score",
                "Uncapped Platform Score",
                "Official Grade",
                "Applicable Critical Cap",
                "Score Reduction From Cap",
                "Assessment Completeness",
                "Weighted Evidence Coverage",
                "Applicable KPI Count",
                "Scored KPI Count",
                "Possible Lower Bound",
                "Possible Upper Bound",
                "Confirmed Critical Conditions",
                "Unevaluated Critical Conditions",
            ],
        ),
        "FactCriticalCondition": (
            [
                {
                    "Assessment Key": _key(row["assessment_date"], row["assessment_version"]),
                    "Condition Key": row["condition_id"],
                    "Trigger Status": row.get("trigger_status"),
                    "Evidence Sufficiency": row.get("evidence_sufficiency"),
                    "Observed Value": row.get("observed_value"),
                    "Applicable Cap": row.get("applicable_cap"),
                    "Contributing Entities": row.get("contributing_entities"),
                    "Triggering Evidence": row.get("triggering_evidence"),
                    "Resolution Evidence": row.get("resolution_evidence"),
                }
                for row in _rows(gold / "FactCriticalCondition.parquet")
            ],
            [
                "Assessment Key",
                "Condition Key",
                "Trigger Status",
                "Evidence Sufficiency",
                "Observed Value",
                "Applicable Cap",
                "Contributing Entities",
                "Triggering Evidence",
                "Resolution Evidence",
            ],
        ),
        "FactImprovementOpportunity": (
            [
                {
                    "Opportunity Key": row["opportunity_id"],
                    "Assessment Key": _key(row["assessment_date"], row["assessment_version"]),
                    "KPI Key": row.get("kpi_id"),
                    "Subject Key": row.get("subject_id"),
                    "Condition Key": row.get("condition_id"),
                    "Scenario Kind": row.get("scenario_kind"),
                    "Current Actual": row.get("current_actual"),
                    "Current KPI Score": row.get("current_kpi_score"),
                    "Target Actual": row.get("target_actual"),
                    "Target Score": row.get("target_score"),
                    "Potential KPI Score Improvement": row.get("potential_kpi_score_improvement"),
                    "Potential Subject Score Improvement": row.get("potential_subject_score_improvement"),
                    "Potential Uncapped Platform Improvement": row.get("potential_uncapped_platform_improvement"),
                    "Potential Official Platform Improvement": row.get("potential_official_platform_improvement"),
                    "Critical Cap Limits Official Gain": row.get("critical_cap_limits_official_gain"),
                    "Action Category": row.get("action_category"),
                    "Reason Code": row.get("reason_code"),
                    "Explanation": row.get("explanation"),
                }
                for row in _rows(gold / "FactImprovementOpportunity.parquet")
            ],
            [
                "Opportunity Key",
                "Assessment Key",
                "KPI Key",
                "Subject Key",
                "Condition Key",
                "Scenario Kind",
                "Current Actual",
                "Current KPI Score",
                "Target Actual",
                "Target Score",
                "Potential KPI Score Improvement",
                "Potential Subject Score Improvement",
                "Potential Uncapped Platform Improvement",
                "Potential Official Platform Improvement",
                "Critical Cap Limits Official Gain",
                "Action Category",
                "Reason Code",
                "Explanation",
            ],
        ),
        "FactKPIContribution": (contributions, ["Assessment Key", "KPI Key", "Entity Id", "Entity Type", "Entity Name", "Contribution Role", "Reason Code"]),
        "DimInactivityClassification": (
            [
                {
                    "Inactivity Classification Key": row["inactivity_classification_key"],
                    "Inactivity Classification": row["inactivity_classification"],
                    "Inactivity Classification Sort": row["inactivity_classification_sort"],
                    "Assignment": row.get("assignment"),
                    "Minimum Days": row.get("min_days"),
                    "Maximum Days": row.get("max_days"),
                }
                for row in _rows(gold / "DimInactivityClassification.parquet")
            ],
            ["Inactivity Classification Key", "Inactivity Classification", "Inactivity Classification Sort", "Assignment", "Minimum Days", "Maximum Days"],
        ),
        "DimActivityOperation": (
            [
                {
                    "Classification Version": row.get("classification_version"),
                    "Operation": row.get("operation"),
                    "Display Name": row.get("display_name"),
                    "Category": row.get("category"),
                    "Item Attribution": row.get("item_attribution"),
                    "Rationale": row.get("rationale"),
                    "Limitations": row.get("limitations"),
                }
                for row in _rows(gold / "DimActivityOperation.parquet")
            ],
            ["Classification Version", "Operation", "Display Name", "Category", "Item Attribution", "Rationale", "Limitations"],
        ),
        "DimAgeBucket": (
            [
                {
                    "Age Bucket Key": row["age_bucket_key"],
                    "Age Bucket": row["age_bucket"],
                    "Age Bucket Sort": row["age_bucket_sort"],
                    "Minimum Days": row.get("min_days"),
                    "Maximum Days": row.get("max_days"),
                }
                for row in _rows(gold / "DimAgeBucket.parquet")
            ],
            ["Age Bucket Key", "Age Bucket", "Age Bucket Sort", "Minimum Days", "Maximum Days"],
        ),
        "DimUsageClassification": (
            [
                {
                    "Usage Classification Key": row["usage_classification_key"],
                    "Usage Classification": row["usage_classification"],
                    "Usage Classification Sort": row["usage_classification_sort"],
                }
                for row in _rows(gold / "DimUsageClassification.parquet")
            ],
            ["Usage Classification Key", "Usage Classification", "Usage Classification Sort"],
        ),
        "DimOwnershipClassification": (
            [
                {
                    "Ownership Classification Key": row["ownership_classification_key"],
                    "Ownership Classification": row["ownership_classification"],
                    "Ownership Classification Sort": row["ownership_classification_sort"],
                }
                for row in _rows(gold / "DimOwnershipClassification.parquet")
            ],
            ["Ownership Classification Key", "Ownership Classification", "Ownership Classification Sort"],
        ),
        "DimFreshnessClassification": (
            [
                {
                    "Freshness Classification Key": row["freshness_classification_key"],
                    "Freshness Classification": row["freshness_classification"],
                    "Freshness Classification Sort": row["freshness_classification_sort"],
                }
                for row in _rows(gold / "DimFreshnessClassification.parquet")
            ],
            ["Freshness Classification Key", "Freshness Classification", "Freshness Classification Sort"],
        ),
        "DimItemType": (
            [
                {
                    "Item Type Key": row["item_type_key"],
                    "Item Type": row["item_type"],
                    "Item Type Sort": row["item_type_sort"],
                    "Unused KPI Eligible Type": row.get("unused_kpi_eligible_type"),
                    "Orphan KPI Eligible Type": row.get("orphan_kpi_eligible_type"),
                }
                for row in _rows(gold / "DimItemType.parquet")
            ],
            ["Item Type Key", "Item Type", "Item Type Sort", "Unused KPI Eligible Type", "Orphan KPI Eligible Type"],
        ),
        "DimAssessmentWorkspace": (
            [
                {
                    "Assessment Workspace Key": row["assessment_workspace_key"],
                    "Assessment Key": row["assessment_key"],
                    "Workspace Key": row["workspace_id"],
                    "Workspace": row.get("workspace_name"),
                    "Workspace Type": row.get("workspace_type"),
                    "Workspace State": row.get("workspace_state"),
                }
                for row in _rows(gold / "DimAssessmentWorkspace.parquet")
            ],
            ["Assessment Workspace Key", "Assessment Key", "Workspace Key", "Workspace", "Workspace Type", "Workspace State"],
        ),
        "DimModelWorkspace": (
            [
                {
                    "Assessment Workspace Key": row["assessment_workspace_key"],
                    "Assessment Key": row["assessment_key"],
                    "Workspace Key": row["workspace_id"],
                    "Workspace": row.get("workspace_name"),
                    "Workspace Type": row.get("workspace_type"),
                    "Workspace State": row.get("workspace_state"),
                }
                for row in _rows(gold / "DimAssessmentWorkspace.parquet")
            ],
            ["Assessment Workspace Key", "Assessment Key", "Workspace Key", "Workspace", "Workspace Type", "Workspace State"],
        ),
        "FactInventoryItem": (
            [
                {
                    "Assessment Key": row["assessment_key"],
                    "Assessment Item Key": row["assessment_item_key"],
                    "Evidence Cutoff": row.get("evidence_cutoff"),
                    "Item Key": row["item_id"],
                    "Item Name": row.get("item_name"),
                    "Item Type Key": row.get("item_type_key"),
                    "Item Type": row.get("item_type"),
                    "Workspace Key": row.get("workspace_id"),
                    "Workspace Name": row.get("workspace_name"),
                    "Workspace Type": row.get("workspace_type"),
                    "Workspace State": row.get("workspace_state"),
                    "Assessment Workspace Key": row.get("assessment_workspace_key"),
                    "Created At": row.get("created_at"),
                    "Deleted At": row.get("deleted_at"),
                    "Lifecycle Status": row.get("lifecycle_status"),
                    "Item Age Days": row.get("item_age_days"),
                    "Age Bucket Key": row.get("age_bucket_key"),
                    "Age Bucket": row.get("age_bucket"),
                    "Age Bucket Sort": row.get("age_bucket_sort"),
                    "Unused KPI In Scope": row.get("unused_kpi_in_scope"),
                    "Unused KPI Eligible": row.get("unused_kpi_eligible"),
                    "Usage Classification Key": row.get("usage_classification_key"),
                    "Usage Classification": row.get("usage_classification"),
                    "Usage Reason": row.get("usage_reason"),
                    "Qualifying Usage In Window": row.get("qualifying_usage_in_window"),
                    "Activity Window Complete": row.get("activity_window_complete"),
                    "Last Qualifying Usage At": row.get("last_qualifying_usage_at"),
                    "Days Since Last Qualifying Usage": row.get("days_since_last_qualifying_usage"),
                    "Never Used Claim Supported": row.get("never_used_claim_supported"),
                    "Last Qualifying Consumption At": row.get("last_qualifying_consumption_at"),
                    "Last Qualifying Consumption Operation": row.get("last_qualifying_consumption_operation"),
                    "Consumption Attribution Method": row.get("consumption_attribution_method"),
                    "Last Maintenance Activity At": row.get("last_maintenance_activity_at"),
                    "Exact Inactivity Age Days": row.get("exact_inactivity_age_days"),
                    "Minimum Confirmed Inactivity Age Days": row.get("minimum_confirmed_inactivity_age_days"),
                    "Inactivity Classification Key": row.get("inactivity_classification_key"),
                    "Inactivity Classification": row.get("inactivity_classification"),
                    "Inactivity Classification Sort": row.get("inactivity_classification_sort"),
                    "Inactivity Evidence Classification": row.get("inactivity_evidence_classification"),
                    "Never Consumed": row.get("never_consumed"),
                    "Consumption Observation Coverage": row.get("consumption_observation_coverage"),
                    "Unused Definition Version": row.get("unused_definition_version"),
                    "Activity Classification Version": row.get("activity_classification_version"),
                    "Ownership Classification Key": row.get("ownership_classification_key"),
                    "Ownership Classification": row.get("ownership_classification"),
                    "Ownership Evidence Status": row.get("ownership_evidence_status"),
                    "Orphan Classification": row.get("orphan_classification"),
                    "Orphan Reason": row.get("orphan_reason"),
                    "Valid Owner Count": row.get("valid_owner_count"),
                    "Active Employee Owner Count": row.get("active_employee_owner_count"),
                    "Approved Non Person Owner Count": row.get("approved_non_person_owner_count"),
                    "Invalid Owner Count": row.get("invalid_owner_count"),
                    "No Active Employee Owner": row.get("no_active_employee_owner"),
                    "Official Orphan": row.get("official_orphan"),
                    "Ownership Assessed": row.get("ownership_assessed"),
                    "Evidence Completeness": row.get("evidence_completeness"),
                    "Snapshot Date": row.get("snapshot_date"),
                }
                for row in _rows(gold / "FactInventoryItem.parquet")
            ],
            [
                "Assessment Key",
                "Assessment Item Key",
                "Evidence Cutoff",
                "Item Key",
                "Item Name",
                "Item Type Key",
                "Item Type",
                "Workspace Key",
                "Workspace Name",
                "Workspace Type",
                "Workspace State",
                "Assessment Workspace Key",
                "Created At",
                "Deleted At",
                "Lifecycle Status",
                "Item Age Days",
                "Age Bucket Key",
                "Age Bucket",
                "Age Bucket Sort",
                "Unused KPI In Scope",
                "Unused KPI Eligible",
                "Usage Classification Key",
                "Usage Classification",
                "Usage Reason",
                "Qualifying Usage In Window",
                "Activity Window Complete",
                "Last Qualifying Usage At",
                "Days Since Last Qualifying Usage",
                "Never Used Claim Supported",
                "Last Qualifying Consumption At",
                "Last Qualifying Consumption Operation",
                "Consumption Attribution Method",
                "Last Maintenance Activity At",
                "Exact Inactivity Age Days",
                "Minimum Confirmed Inactivity Age Days",
                "Inactivity Classification Key",
                "Inactivity Classification",
                "Inactivity Classification Sort",
                "Inactivity Evidence Classification",
                "Never Consumed",
                "Consumption Observation Coverage",
                "Unused Definition Version",
                "Activity Classification Version",
                "Ownership Classification Key",
                "Ownership Classification",
                "Ownership Evidence Status",
                "Orphan Classification",
                "Orphan Reason",
                "Valid Owner Count",
                "Active Employee Owner Count",
                "Approved Non Person Owner Count",
                "Invalid Owner Count",
                "No Active Employee Owner",
                "Official Orphan",
                "Ownership Assessed",
                "Evidence Completeness",
                "Snapshot Date",
            ],
        ),
        "FactItemOwner": (
            [
                {
                    "Assessment Key": row["assessment_key"],
                    "Item Key": row["item_id"],
                    "Item Type Key": row.get("item_type_key"),
                    "Assessment Workspace Key": row.get("assessment_workspace_key"),
                    "Owner Principal Key": row.get("owner_principal_id"),
                    "Owner Kind": row.get("owner_kind"),
                    "Owner Status": row.get("owner_status"),
                    "Owner Validity": row.get("owner_validity"),
                    "Effective From": row.get("effective_from"),
                    "Effective To": row.get("effective_to"),
                    "Is Valid Owner": row.get("is_valid_owner"),
                    "Is Active Employee Owner": row.get("is_active_employee_owner"),
                    "Is Approved Non Person Owner": row.get("is_approved_non_person_owner"),
                }
                for row in _rows(gold / "FactItemOwner.parquet")
            ],
            [
                "Assessment Key",
                "Item Key",
                "Item Type Key",
                "Assessment Workspace Key",
                "Owner Principal Key",
                "Owner Kind",
                "Owner Status",
                "Owner Validity",
                "Effective From",
                "Effective To",
                "Is Valid Owner",
                "Is Active Employee Owner",
                "Is Approved Non Person Owner",
            ],
        ),
        "FactModelFreshness": (
            [
                {
                    "Assessment Key": row["assessment_key"],
                    "Evidence Cutoff": row.get("evidence_cutoff"),
                    "Model Key": row["model_id"],
                    "Semantic Model": row.get("model_name"),
                    "Workspace Key": row.get("workspace_id"),
                    "Workspace Name": row.get("workspace_name"),
                    "Assessment Workspace Key": row.get("assessment_workspace_key"),
                    "Associated Report Count": row.get("associated_report_count"),
                    "Refresh Dependent": row.get("refresh_dependent"),
                    "Freshness Class": row.get("freshness_class"),
                    "Max Age Hours": row.get("max_age_hours"),
                    "Last Successful Refresh At": row.get("last_successful_refresh_at"),
                    "Hours Since Last Successful Refresh": row.get("hours_since_last_successful_refresh"),
                    "Days Since Last Successful Refresh": row.get("days_since_last_successful_refresh"),
                    "Freshness Classification Key": row.get("freshness_classification_key"),
                    "Freshness Classification": row.get("freshness_classification"),
                    "Stale Status": row.get("stale_status"),
                    "Refresh Evidence Status": row.get("refresh_evidence_status"),
                    "Refresh KPI Eligible": row.get("refresh_kpi_eligible"),
                    "Last Refresh Status": row.get("last_refresh_status"),
                }
                for row in _rows(gold / "FactModelFreshness.parquet")
            ],
            [
                "Assessment Key",
                "Evidence Cutoff",
                "Model Key",
                "Semantic Model",
                "Workspace Key",
                "Workspace Name",
                "Assessment Workspace Key",
                "Associated Report Count",
                "Refresh Dependent",
                "Freshness Class",
                "Max Age Hours",
                "Last Successful Refresh At",
                "Hours Since Last Successful Refresh",
                "Days Since Last Successful Refresh",
                "Freshness Classification Key",
                "Freshness Classification",
                "Stale Status",
                "Refresh Evidence Status",
                "Refresh KPI Eligible",
                "Last Refresh Status",
            ],
        ),
        "FactReportModelBinding": (
            [
                {
                    "Assessment Key": row["assessment_key"],
                    "Evidence Cutoff": row.get("evidence_cutoff"),
                    "Binding Row Key": row.get("binding_row_key"),
                    "Report Key": row.get("report_id"),
                    "Report Name": row.get("report_name"),
                    "Report Workspace Key": row.get("report_workspace_id"),
                    "Workspace Name": row.get("report_workspace_name") or row.get("model_workspace_name"),
                    "Report Assessment Workspace Key": row.get("report_assessment_workspace_key"),
                    "Model Key": row.get("model_id"),
                    "Semantic Model": row.get("model_name"),
                    "Model Workspace Key": row.get("model_workspace_id"),
                    "Model Workspace Name": row.get("model_workspace_name"),
                    "Model Assessment Workspace Key": row.get("model_assessment_workspace_key"),
                    "Has Associated Report": row.get("has_associated_report"),
                    "Binding Evidence Status": row.get("binding_evidence_status"),
                    "Last Successful Refresh At": row.get("last_successful_refresh_at"),
                    "Last Successful Refresh Date": None if not row.get("last_successful_refresh_at") else str(row.get("last_successful_refresh_at"))[:10],
                    "Hours Since Last Successful Refresh": row.get("hours_since_last_successful_refresh"),
                    "Days Since Last Successful Refresh": row.get("days_since_last_successful_refresh"),
                    "Max Age Hours": row.get("max_age_hours"),
                    "Freshness Class": row.get("freshness_class"),
                    "Freshness Classification Key": row.get("freshness_classification_key"),
                    "Freshness Classification": row.get("freshness_classification"),
                    "Stale Status": row.get("stale_status"),
                    "Refresh Evidence Status": row.get("refresh_evidence_status"),
                }
                for row in _rows(gold / "FactReportModelBinding.parquet")
            ],
            [
                "Assessment Key",
                "Evidence Cutoff",
                "Binding Row Key",
                "Report Key",
                "Report Name",
                "Report Workspace Key",
                "Workspace Name",
                "Report Assessment Workspace Key",
                "Model Key",
                "Semantic Model",
                "Model Workspace Key",
                "Model Workspace Name",
                "Model Assessment Workspace Key",
                "Has Associated Report",
                "Binding Evidence Status",
                "Last Successful Refresh At",
                "Last Successful Refresh Date",
                "Hours Since Last Successful Refresh",
                "Days Since Last Successful Refresh",
                "Max Age Hours",
                "Freshness Class",
                "Freshness Classification Key",
                "Freshness Classification",
                "Stale Status",
                "Refresh Evidence Status",
            ],
        ),
    }

    manifest = {
        "evidence_generation_version": analytics.get("evidence_generation_version"),
        "scoring_configuration": config["configuration_id"],
        "source_analytics": analytics_dir.name,
        "data_folder_placeholder": PLACEHOLDER,
        "tables": {},
    }
    source_counts = {
        "FactAssessmentKPI": len(_rows(gold / "FactAssessmentKPI.parquet")),
        "FactAssessmentKPIScore": len(_rows(gold / "FactAssessmentKPIScore.parquet")),
        "FactAssessmentSubject": len(_rows(gold / "FactAssessmentSubject.parquet")),
        "FactAssessmentPlatform": len(_rows(gold / "FactAssessmentPlatform.parquet")),
        "FactCriticalCondition": len(_rows(gold / "FactCriticalCondition.parquet")),
        "FactImprovementOpportunity": len(_rows(gold / "FactImprovementOpportunity.parquet")),
        "FactKPIContribution": len(_rows(gold / "FactKPIContribution.parquet")),
    }
    for name, (rows, columns) in tables.items():
        path = export_dir / f"{name}.csv"
        _write_csv(path, rows, columns)
        manifest["tables"][name] = {
            "export_rows": len(rows),
            "source_rows": source_counts.get(name, len(rows)),
            "sha256": _sha256(path),
            "columns": columns,
        }
    (export_dir / "export-manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Export Gold analytical and scoring tables for the Power BI model.")
    parser.add_argument("--analytics", required=True, help="Analytics output directory containing gold/.")
    parser.add_argument("--export", default=str(PROJECT / "sample-data"), help="Destination folder for CSV exports.")
    args = parser.parse_args()
    manifest = export(Path(args.analytics), Path(args.export))
    print(f"Exported {len(manifest['tables'])} tables to {args.export}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
