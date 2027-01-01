"""Gold v2 contract and referential checks."""

from __future__ import annotations

from platform_intelligence.gold_v2.schema import IMPLEMENTED_TABLES, IMPLEMENTED_VIEWS, TABLE_COLUMNS


class QualityError(RuntimeError):
    pass


def validate_tables(tables: dict[str, list[dict]], expected_assessments: int | None = 8, expected_kpis: int | None = 56, require_august_pair: bool = True) -> dict:
    failures = []
    keys = {
        "gold_assessment_context": "assessment_key",
        "gold_date": "date_key",
        "gold_transformation_run": "gold_run_id",
        "gold_business_rule_version": "rule_version_id",
        "dim_workspace_as_of": "workspace_as_of_id",
        "dim_content_as_of": "content_as_of_id",
        "dim_semantic_model_as_of": "model_as_of_id",
        "dim_principal_as_of": "principal_as_of_id",
        "dim_capacity_as_of": "capacity_as_of_id",
        "dim_gateway_as_of": "gateway_as_of_id",
        "fact_content_lifecycle": "lifecycle_fact_id",
        "fact_content_inactivity": "inactivity_fact_id",
        "fact_activity_attribution": "attribution_fact_id",
        "fact_ownership_state": "ownership_fact_id",
        "fact_workspace_access_state": "access_fact_id",
        "fact_item_permission_state": "permission_fact_id",
        "fact_governance_exception": "exception_fact_id",
        "fact_approved_external_admin": "admin_fact_id",
        "fact_workspace_governance_classification": "governance_class_id",
        "fact_freshness_requirement": "freshness_req_id",
        "fact_model_refresh_state": "refresh_state_id",
        "fact_evidence_sufficiency": "sufficiency_id",
        "fact_assessment_kpi": "assessment_kpi_id",
        "fact_kpi_contribution": "contribution_id",
    }
    for name in IMPLEMENTED_TABLES + IMPLEMENTED_VIEWS:
        rows = tables.get(name)
        if rows is None:
            failures.append(f"missing table {name}")
            continue
        columns = TABLE_COLUMNS[name]
        for row in rows:
            missing = [column for column in columns if column not in row]
            if missing:
                failures.append(f"{name} missing columns {missing[:5]}")
                break
        key = keys.get(name)
        if key:
            values = [row.get(key) for row in rows]
            if any(value in {None, ""} for value in values):
                failures.append(f"{name} has null primary key")
            if len(values) != len(set(values)):
                failures.append(f"{name} primary key is not unique")
    assessments = {row["assessment_key"] for row in tables.get("gold_assessment_context") or []}
    if expected_assessments is not None and len(assessments) != expected_assessments:
        failures.append(f"expected {expected_assessments} assessment identities, found {len(assessments)}")
    kpis = tables.get("fact_assessment_kpi") or []
    if expected_kpis is not None and len(kpis) != expected_kpis:
        failures.append(f"expected {expected_kpis} KPI dispositions, found {len(kpis)}")
    for row in kpis:
        if row.get("assessment_key") not in assessments:
            failures.append("KPI assessment key is not in assessment context")
            break
        numerator = row.get("numerator")
        denominator = row.get("denominator")
        if numerator is not None and denominator is not None and numerator > denominator:
            failures.append(f"{row.get('kpi_id')} numerator exceeds denominator")
            break
        if row.get("actual_value") is not None and denominator in {0, 0.0}:
            failures.append(f"{row.get('kpi_id')} reported an actual with a zero denominator")
            break
    if require_august_pair:
        originals = [row for row in tables.get("gold_assessment_context") or [] if row.get("assessment_date") == "2026-08-31" and not row.get("is_restated")]
        restated = [row for row in tables.get("gold_assessment_context") or [] if row.get("assessment_date") == "2026-08-31" and row.get("is_restated")]
        if len(originals) != 1 or len(restated) != 1:
            failures.append("original and restated August assessments are not both present")
    isolated = {"gold_date", "gold_transformation_run", "gold_business_rule_version"}
    for name in IMPLEMENTED_TABLES + IMPLEMENTED_VIEWS:
        if name in isolated:
            continue
        for row in tables.get(name) or []:
            if row.get("assessment_key") not in assessments:
                failures.append(f"{name} contains an assessment key outside the assessment context")
                break
    return {"ok": not failures, "failures": failures, "table_counts": {name: len(tables.get(name) or []) for name in IMPLEMENTED_TABLES + IMPLEMENTED_VIEWS}}
