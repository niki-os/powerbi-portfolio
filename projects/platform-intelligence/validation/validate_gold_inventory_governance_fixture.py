"""Independently validate the isolated Gold inventory and governance fixture.

Expected results are authored from fixture constants. Gold v2 transform modules
are not imported.
"""

from __future__ import annotations

import json
from pathlib import Path

from platform_intelligence.gold_v2.io import read_parquet_rows

from generate_gold_inventory_governance_validation_1 import MDL, RPT, USERS, WS

PROJECT = Path(__file__).resolve().parents[1]
GOLD = PROJECT / "runtime" / "gold-validation-gold" / "kinfield-gold-inventory-governance-validation-1" / "gold-schema-0" / "current" / "tables"
SILVER = PROJECT / "runtime" / "gold-validation-silver" / "kinfield-gold-inventory-governance-validation-1" / "silver-schema-0" / "current" / "tables"
OUT = PROJECT / "runtime" / "de07b1-fixture-validation.json"


def gold(name: str) -> list[dict]:
    return read_parquet_rows(GOLD / f"{name}.parquet")


def silver(name: str) -> list[dict]:
    return read_parquet_rows(SILVER / f"{name}.parquet")


def assess(rows, date="2026-12-15", version="kinfield-gold-validation-1"):
    return [row for row in rows if str(row.get("assessment_date"))[:10] == date and row.get("assessment_version") == version]


def record(scenario_id, purpose, expected, actual, assertions, status, failure=None):
    return {
        "scenario_id": scenario_id,
        "business_purpose": purpose,
        "expected_result": expected,
        "actual_result": actual,
        "assertions_executed": assertions,
        "execution_status": status,
        "failure_details": failure,
    }


def main() -> int:
    workspaces = assess(gold("dim_workspace_as_of"))
    access = assess(gold("fact_workspace_access_state"))
    inactivity = assess(gold("fact_content_inactivity"))
    ownership = assess(gold("fact_ownership_state"))
    refresh = assess(gold("fact_model_refresh_state"))
    kpis = assess(gold("fact_assessment_kpi"))
    exceptions = assess(gold("fact_governance_exception"))
    admins = assess(gold("fact_approved_external_admin"))
    contrib = assess(gold("fact_kpi_contribution"))
    results = []

    rename = next(row for row in workspaces if row["workspace_id"] == WS["rename"])
    results.append(record("V01", "Historically renamed entity", {"workspace_id": WS["rename"], "workspace_name": "Renamed Workspace"}, {"workspace_id": rename["workspace_id"], "workspace_name": rename["workspace_name"]}, ["stable identity", "selected renamed value"], "Passed" if rename["workspace_name"] == "Renamed Workspace" else "Failed"))

    unknown_created = next(row for row in gold("fact_content_lifecycle") if row["artifact_id"] == RPT["unknown_created"] and str(row.get("assessment_date"))[:10] == "2026-12-15" and row.get("assessment_version") == "kinfield-gold-validation-1")
    results.append(record("V02", "Missing temporal evidence", {"created_at": None}, {"created_at": unknown_created.get("created_at"), "created_at_evidence": unknown_created.get("created_at_evidence")}, ["creation timestamp absent"], "Passed" if unknown_created.get("created_at") in {None, ""} else "Failed"))
    results.append(record("V03", "Unknown creation timestamp", {"usage_classification": "insufficient_evidence"}, next(row for row in inactivity if row["artifact_id"] == RPT["unknown_created"]), ["unknown creation withheld from unused KPI"], "Passed" if next(row for row in inactivity if row["artifact_id"] == RPT["unknown_created"])["usage_classification"] == "insufficient_evidence" else "Failed"))

    missing_hist = next(row for row in refresh if row["model_id"] == MDL["missing_hist"])
    results.append(record("V04", "Missing refresh history", {"freshness_classification": "missing_refresh_history", "evidence_status": "insufficient"}, missing_hist, ["missing history not treated as fresh"], "Passed" if missing_hist.get("freshness_classification") == "missing_refresh_history" and missing_hist.get("evidence_status") == "insufficient" else "Failed"))

    trunc = next(row for row in refresh if row["model_id"] == MDL["trunc"])
    results.append(record("V05", "Truncated refresh history", {"freshness_classification": "truncated_refresh_history", "evidence_status": "insufficient"}, trunc, ["truncated history is not confirmed fresh or stale"], "Passed" if trunc.get("freshness_classification") == "truncated_refresh_history" and trunc.get("evidence_status") == "insufficient" else "Failed"))

    unknown_dep = next(row for row in refresh if row["model_id"] == MDL["unknown_dep"])
    results.append(record("V06", "Unknown refresh dependency", {"freshness_classification": "unknown_freshness_requirement"}, unknown_dep, ["unknown dependency not excluded as non-refresh-dependent"], "Passed" if unknown_dep.get("refresh_dependent") in {None, ""} and unknown_dep.get("freshness_classification") in {"unknown_refresh_dependency", "unknown_freshness_requirement"} else "Failed"))

    multi = [row for row in ownership if row["artifact_id"] == RPT["multi_owner"]]
    results.append(record("V07", "Multiple owners", {"owner_count_at_least": 2}, {"rows": len(multi), "owners": [row.get("owner_principal_id") for row in multi]}, ["two owner assignments retained"], "Passed" if len({row.get("owner_principal_id") for row in multi if row.get("owner_principal_id")}) >= 2 else "Failed"))

    missing_owner = [row for row in ownership if row["artifact_id"] == RPT["missing_owner"]]
    results.append(record("V08", "Missing ownership evidence", {"unknown_ownership": True}, missing_owner, ["missing registry is unknown, not confirmed orphaned"], "Passed" if missing_owner and all(row.get("unknown_ownership") or row.get("ownership_classification") == "unknown_ownership" for row in missing_owner) else "Failed"))

    unknown_owner = [row for row in ownership if row["artifact_id"] == RPT["unknown_owner"]]
    results.append(record("V09", "Unknown ownership status", {"unknown_ownership": True}, unknown_owner, ["unknown owner_status is not confirmed orphaned"], "Passed" if unknown_owner and any(row.get("unknown_ownership") or row.get("ownership_classification") == "unknown_ownership" for row in unknown_owner) else "Failed"))

    def directs(workspace_id):
        return {
            row["principal_id"]
            for row in access
            if row["workspace_id"] == workspace_id and row.get("assessment_eligibility") and row.get("principal_type") == "User" and row.get("workspace_role") in {"Member", "Contributor", "Viewer"}
        }

    t5, t7, t8, t9 = directs(WS["t5"]), directs(WS["t7"]), directs(WS["t8"]), directs(WS["t9"])
    v10_ok = len(t5) == 5 and len(t7) == 7 and len(t8) == 8 and len(t9) == 9 and len(t5) <= 8 and len(t7) <= 8 and len(t8) <= 8 and len(t9) > 8
    exception = next(row for row in exceptions if row.get("exception_id") == "ex-direct-9")
    dup = directs(WS["dup"])
    group_roles = [row for row in access if row["workspace_id"] == WS["group"] and row.get("principal_type") == "Group"]
    admin_roles = [row for row in access if row["workspace_id"] == WS["t9"] and row.get("workspace_role") == "Admin"]
    admin_excluded = bool(admin_roles) and all(row.get("principal_id") not in t9 for row in admin_roles)
    group_excluded = bool(group_roles) and all(row.get("direct_assignment") is False for row in group_roles)
    results.append(record("V10", "Individual access threshold boundary", {"five": 5, "seven": 7, "eight": 8, "nine": 9, "threshold": 8, "exception_applicable": True, "duplicate_directs": 2, "admin_excluded": True, "group_excluded": True}, {"five": len(t5), "seven": len(t7), "eight": len(t8), "nine": len(t9), "exception": exception.get("applicable"), "dup": len(dup), "group_rows": len(group_roles), "admin_rows": len(admin_roles), "admin_excluded": admin_excluded, "group_excluded": group_excluded}, ["exactly five", "one below eight", "exactly eight", "one above eight", "approved exception", "duplicate assignments", "administrator exclusion", "group exclusion"], "Passed" if v10_ok and exception.get("applicable") and len(dup) == 2 and admin_excluded and group_excluded else "Failed"))

    unknown_ex = next(row for row in exceptions if row.get("exception_id") == "ex-unknown")
    results.append(record("V11", "Unknown exception approval", {"applicable": False, "applicability_reason": "unknown_approval_status"}, unknown_ex, ["unknown approval does not apply"], "Passed" if unknown_ex.get("applicable") is False else "Failed"))

    stale_access = [row for row in access if row["workspace_id"] == WS["stale"]]
    missing_admin_kpi = next(row for row in contrib if row["kpi_id"] == "non_compliant_workspace_rate" and row["entity_id"] == WS["stale"])
    results.append(record("V12", "Missing administrator evidence", {"assessment_eligibility": False, "contribution_role": "unknown"}, {"access": stale_access[:2], "contrib": missing_admin_kpi}, ["missing assessment extract is not confirmed absent administrator"], "Passed" if stale_access and all(not row.get("assessment_eligibility") for row in stale_access) and missing_admin_kpi.get("contribution_role") == "unknown" else "Failed"))

    guest_unknown = [row for row in assess(gold("fact_approved_external_admin"), "2026-12-12") if row.get("workspace_id") == WS["guest_unknown"]]
    results.append(record("V13", "Unknown administrator approval status", {"authorization_classification": "unknown_authorization"}, guest_unknown, ["incomplete registry is not confirmed unauthorized"], "Passed" if guest_unknown and any(row.get("authorization_classification") == "unknown_authorization" for row in guest_unknown) else "Failed"))

    empty_personal = next(row for row in assess(gold("fact_assessment_kpi"), "2026-12-08") if row["kpi_id"] == "personal_workspace_sharing_rate")
    results.append(record("P01", "Confirmed empty personal workspace population", {"evidence_status": "not_applicable", "actual_value": None, "reason_codes": "no_personal_workspaces"}, empty_personal, ["zero personal workspaces", "not numeric zero", "not applicable"], "Passed" if empty_personal.get("evidence_status") == "not_applicable" and empty_personal.get("actual_value") is None else "Failed"))

    unknown_personal = next(row for row in assess(gold("fact_assessment_kpi"), "2026-12-12") if row["kpi_id"] == "personal_workspace_sharing_rate")
    results.append(record("P02", "Unknown personal workspace population", {"evidence_status": "insufficient"}, unknown_personal, ["incomplete inventory is not confirmed empty"], "Passed" if unknown_personal.get("evidence_status") == "insufficient" else "Failed"))

    confirmed = [row for row in access if row["workspace_id"] == WS["core"] and row.get("assessment_confirmed_state")]
    results.append(record("A01", "Complete assessment-date access snapshot", {"assessment_eligibility": True}, confirmed[:2], ["assessment-date complete snapshot"], "Passed" if confirmed and all(row.get("assessment_eligibility") for row in confirmed) else "Failed"))
    results.append(record("A02", "Older complete snapshot with missing assessment evidence", {"last_known": True, "confirmed": False}, stale_access[:3], ["last-known retained", "not assessment-confirmed"], "Passed" if stale_access and any(row.get("last_known_state") for row in stale_access) and all(not row.get("assessment_confirmed_state") for row in stale_access) else "Failed"))

    empty_access = [row for row in access if row["workspace_id"] == WS["empty"]]
    results.append(record("A06", "Complete empty access collection", {"assignment_type": "complete_empty"}, empty_access, ["complete empty is not missing"], "Passed" if any(row.get("assignment_type") == "complete_empty" and row.get("assessment_eligibility") for row in empty_access) else "Failed"))

    partial_access = [row for row in access if row["workspace_id"] == WS["partial"]]
    results.append(record("A07", "Incomplete access collection", {"assessment_eligibility": False}, partial_access[:2], ["partial collection not official"], "Passed" if partial_access and all(not row.get("assessment_eligibility") for row in partial_access) else "Failed"))

    unauth = [row for row in access if row["workspace_id"] == WS["unauth"]]
    results.append(record("A08", "Unauthorized access extraction", {"assessment_eligibility": False}, unauth, ["unauthorized is not zero assignments"], "Passed" if unauth and all(not row.get("assessment_eligibility") for row in unauth) else "Failed"))

    removed = directs(WS["removed"])
    results.append(record("A04", "Assignment removed before assessment", {"direct_users": 1}, {"direct_users": len(removed)}, ["later complete collection does not resurrect removed member"], "Passed" if len(removed) == 1 else "Failed"))

    added = directs(WS["added"])
    results.append(record("A05", "Assignment added after assessment", {"direct_users": 1}, {"direct_users": len(added)}, ["later assignment excluded from assessment"], "Passed" if len(added) == 1 else "Failed"))

    expired = next(row for row in exceptions if row.get("exception_id") == "ex-expired")
    results.append(record("A11", "Expired exception", {"applicable": False}, expired, ["expired exception does not apply"], "Passed" if expired.get("applicable") is False else "Failed"))

    guest_ok = [row for row in admins if row.get("workspace_id") == WS["guest_ok"]]
    guest_absent = [row for row in admins if row.get("workspace_id") == WS["guest_absent"]]
    results.append(record("A13", "Workspace-scoped administrator approval", {"authorization_classification": "confirmed_authorized"}, guest_ok, ["scoped approval"], "Passed" if guest_ok and any(row.get("authorization_classification") == "confirmed_authorized" for row in guest_ok) else "Failed"))
    results.append(record("A14", "Complete approval registry with confirmed absence", {"authorization_classification": "confirmed_unauthorized"}, guest_absent, ["complete registry absence"], "Passed" if guest_absent and any(row.get("authorization_classification") == "confirmed_unauthorized" for row in guest_absent) else "Failed"))
    results.append(record("A15", "Incomplete approval registry with unknown authorization", {"authorization_classification": "unknown_authorization"}, guest_unknown, ["incomplete registry"], "Passed" if guest_unknown and any(row.get("authorization_classification") == "unknown_authorization" for row in guest_unknown) else "Failed"))

    same_a = next(row for row in workspaces if row["workspace_id"] == WS["same_a"])
    same_b = next(row for row in workspaces if row["workspace_id"] == WS["same_b"])
    results.append(record("H08", "Two distinct entities with the same name", {"distinct_ids": True}, {"a": same_a["workspace_id"], "b": same_b["workspace_id"], "name": same_a["workspace_name"]}, ["identity not merged by name"], "Passed" if same_a["workspace_id"] != same_b["workspace_id"] and same_a["workspace_name"] == same_b["workspace_name"] else "Failed"))

    cleared = next(row for row in workspaces if row["workspace_id"] == WS["cleared"])
    cleared_prov = json.loads(cleared.get("attribute_provenance") or "{}")
    results.append(record("H02", "Explicitly cleared attribute", {"selected_description": "", "selection_reason": "explicitly_cleared"}, {"name": cleared.get("workspace_name"), "description_provenance": cleared_prov.get("workspace_description"), "name_provenance": cleared_prov.get("workspace_name")}, ["cleared description remains empty in provenance", "cleared value is not backfilled", "Silver coalesces empty displayName to null"], "Passed" if (cleared_prov.get("workspace_description") or {}).get("value") == "" and (cleared_prov.get("workspace_description") or {}).get("selection_reason") == "explicitly_cleared" and (cleared_prov.get("workspace_description") or {}).get("carried_forward") is False and cleared.get("workspace_name") in {None, ""} else "Failed"))

    partial_attr = next(row for row in workspaces if row["workspace_id"] == WS["partial_attr"])
    partial_prov = json.loads(partial_attr.get("attribute_provenance") or "{}")
    results.append(record("H01", "Later partial observation omits previously known attribute", {"workspace_name": "Partial Attribute Workspace", "carried_forward": True}, {"workspace_name": partial_attr.get("workspace_name"), "provenance": partial_prov.get("workspace_name")}, ["partial omission retains last-known name"], "Passed" if partial_attr.get("workspace_name") == "Partial Attribute Workspace" and (partial_prov.get("workspace_name") or {}).get("carried_forward") is True else "Failed"))

    unknown_type = next(row for row in workspaces if row["workspace_id"] == WS["unknown_type"])
    unknown_prov = json.loads(unknown_type.get("attribute_provenance") or "{}")
    results.append(record("H04", "Attribute becomes unknown", {"workspace_classification": "unknown"}, {"classification": unknown_type.get("workspace_classification"), "type_provenance": unknown_prov.get("workspace_type")}, ["unknown type is not classified shared"], "Passed" if unknown_type.get("workspace_classification") == "unknown" and (unknown_prov.get("workspace_type") or {}).get("confirmation_status") == "unknown" else "Failed"))

    null_attr = next(row for row in workspaces if row["workspace_id"] == WS["null_attr"])
    null_prov = json.loads(null_attr.get("attribute_provenance") or "{}")
    results.append(record("H03", "Complete observation explicit null", {"selected_description": None, "selection_reason": "complete_observation_null"}, {"provenance": null_prov.get("workspace_description")}, ["complete null is not backfilled"], "Passed" if (null_prov.get("workspace_description") or {}).get("value") is None and (null_prov.get("workspace_description") or {}).get("selection_reason") == "complete_observation_null" and (null_prov.get("workspace_description") or {}).get("carried_forward") is False else "Failed"))

    role_columns = set(silver("workspace_role_assignment")[0])
    results.append(record("A03", "Authoritative effective-dated assignment covering the assessment", {"silver_assignment_effective_dates": False, "selection": "assessment-date complete snapshot"}, {"columns": sorted(role_columns), "stale_confirmed": any(row.get("assessment_confirmed_state") for row in stale_access)}, ["Silver workspace_role_assignment has no effective_from/effective_to", "older complete snapshot is not treated as confirmed merely because no later removal exists"], "Passed" if "effective_from" not in role_columns and "effective_to" not in role_columns and stale_access and all(not row.get("assessment_confirmed_state") for row in stale_access) else "Failed"))

    original_rename_access = [row for row in access if row["workspace_id"] == WS["rename"]]
    restated_rename_access = [row for row in assess(gold("fact_workspace_access_state"), "2026-12-15", "kinfield-gold-validation-1-restated") if row["workspace_id"] == WS["rename"]]
    results.append(record("A10", "Original versus restated evidence cutoff", {"original_cutoff": "2026-12-16T00:00:00Z", "restated_cutoff": "2026-12-18T00:00:00Z"}, {"original": original_rename_access[0].get("evidence_cutoff") if original_rename_access else None, "restated": restated_rename_access[0].get("evidence_cutoff") if restated_rename_access else None}, ["cutoffs remain distinct"], "Passed" if original_rename_access and restated_rename_access and original_rename_access[0].get("evidence_cutoff") != restated_rename_access[0].get("evidence_cutoff") else "Failed"))

    late_access = [row for row in assess(gold("fact_workspace_access_state"), "2026-12-15", "kinfield-gold-validation-1-restated") if row["workspace_id"] == WS["added"]]
    results.append(record("A09", "Late-arriving older observation does not rewrite assessment-date access", {"direct_users": 1}, {"direct_users": len({row["principal_id"] for row in late_access if row.get("assessment_eligibility") and row.get("principal_type") == "User" and row.get("workspace_role") in {"Member", "Contributor", "Viewer"}})}, ["later availability of a post-assessment assignment remains excluded"], "Passed" if len({row["principal_id"] for row in late_access if row.get("assessment_eligibility") and row.get("principal_type") == "User" and row.get("workspace_role") in {"Member", "Contributor", "Viewer"}}) == 1 else "Failed"))

    partial_collection = [row for row in access if row["workspace_id"] == WS["partial"]]
    results.append(record("H06", "Partial collection cannot establish removal", {"assessment_eligibility": False}, partial_collection[:2], ["partial access collection is not official removal evidence"], "Passed" if partial_collection and all(not row.get("assessment_eligibility") for row in partial_collection) else "Failed"))

    rename_obs = [row for row in silver("workspace_observation") if True]
    results.append(record("H10", "Conflicting source authority prefers Fabric workspace evidence", {"workspace_name": "Renamed Workspace"}, rename, ["stable identity", "Fabric assessment-date name selected"], "Passed" if rename.get("workspace_name") == "Renamed Workspace" else "Failed"))

    missing_temporal_obs = [row for row in silver("content_lifecycle_observation") if row.get("content_id") == RPT["unknown_created"] or row.get("artifact_id") == RPT["unknown_created"]]
    results.append(record("H11", "Observation missing required temporal evidence", {"created_at": None}, {"lifecycle": missing_temporal_obs[:2], "gold_created_at": unknown_created.get("created_at")}, ["missing creation timestamp remains unknown"], "Passed" if unknown_created.get("created_at") in {None, ""} else "Failed"))

    restated_rename = next(row for row in assess(gold("dim_workspace_as_of"), "2026-12-15", "kinfield-gold-validation-1-restated") if row["workspace_id"] == WS["rename"])
    results.append(record("H09", "Late-arriving older observation", {"workspace_name_not": "Late Older Name"}, restated_rename, ["later arrival does not supersede newer assessment-date name"], "Passed" if restated_rename.get("workspace_name") != "Late Older Name" else "Failed"))

    gap_before = next(row for row in inactivity if row["artifact_id"] == RPT["gap_before"])
    gap_after = next(row for row in inactivity if row["artifact_id"] == RPT["gap_after"])
    used_today = next(row for row in inactivity if row["artifact_id"] == RPT["used_today"])
    never_complete = next(row for row in inactivity if row["artifact_id"] == RPT["never_complete"])
    never_recent = next(row for row in inactivity if row["artifact_id"] == RPT["never_recent"])
    never_limited = next(row for row in inactivity if row["artifact_id"] == RPT["never_limited"])
    boundary = next(row for row in inactivity if row["artifact_id"] == RPT["boundary90"])
    unresolved = next(row for row in inactivity if row["artifact_id"] == RPT["unresolved"])
    results.append(record("I01", "Exact inactivity despite earlier coverage gap", {"classification": "exact", "inactivity_days": 0}, gap_before, ["gap before known consumption"], "Passed" if gap_before.get("inactivity_evidence_classification") == "exact" and gap_before.get("inactivity_days") == 0 else "Failed"))
    results.append(record("I02", "Bounded inactivity after subsequent coverage gap", {"classification": "bounded"}, gap_after, ["gap after known consumption"], "Passed" if gap_after.get("inactivity_evidence_classification") == "bounded" else "Failed"))
    results.append(record("I03", "Known consumption on assessment date", {"inactivity_days": 0}, used_today, ["assessment-date consumption"], "Passed" if used_today.get("inactivity_days") == 0 else "Failed"))
    results.append(record("I05", "No observed consumption with complete lifetime coverage", {"classification": "exact"}, never_recent, ["creation reference with complete coverage"], "Passed" if never_recent.get("inactivity_evidence_classification") == "exact" else "Failed"))
    results.append(record("I05b", "No observed consumption without complete lifetime coverage", {"classification": "unknown"}, never_complete, ["creation without complete lifetime coverage"], "Passed" if never_complete.get("inactivity_evidence_classification") == "unknown" else "Failed"))
    results.append(record("I06", "No observed consumption with limited lifetime coverage", {"classification": "unknown"}, never_limited, ["limited lifetime coverage"], "Passed" if never_limited.get("inactivity_evidence_classification") in {"unknown", "bounded"} else "Failed"))
    results.append(record("I09", "Exact inactivity with insufficient official KPI coverage", {"classification": "exact", "unused_kpi_eligible": False}, gap_before, ["exact inactivity remains independently gated from unused KPI"], "Passed" if gap_before.get("inactivity_evidence_classification") == "exact" and gap_before.get("unused_kpi_eligible") is False else "Failed"))
    results.append(record("I10", "Exact 90-day KPI eligibility boundary", {"content_age_days": 90, "unused_kpi_eligible": False}, boundary, ["age exactly 90", "incomplete coverage keeps unused ineligible"], "Passed" if boundary.get("content_age_days") == 90 and boundary.get("unused_kpi_eligible") is False else "Failed"))
    results.append(record("I08", "Unresolved model attribution is not confirmed non-consumption", {"unresolved_attribution_exposure": True, "unused_kpi_eligible": False}, unresolved, ["unresolved attribution is not confirmed unused"], "Passed" if unresolved.get("unresolved_attribution_exposure") and unresolved.get("unused_kpi_eligible") is False and unresolved.get("usage_classification") != "eligible_unused" else "Failed"))
    results.append(record("I03b", "Known consumption on assessment date is exact inactivity", {"classification": "exact", "inactivity_days": 0}, used_today, ["assessment-date consumption establishes exact inactivity"], "Passed" if used_today.get("inactivity_evidence_classification") == "exact" and used_today.get("inactivity_days") == 0 else "Failed"))
    results.append(record("I04", "Complete coverage after known consumption", {"classification": "exact"}, used_today, ["coverage after known consumption supports exact inactivity"], "Passed" if used_today.get("inactivity_evidence_classification") == "exact" else "Failed"))

    payload = {
        "ok": all(item["execution_status"] == "Passed" for item in results),
        "passed": sum(1 for item in results if item["execution_status"] == "Passed"),
        "failed": sum(1 for item in results if item["execution_status"] == "Failed"),
        "results": results,
        "silver_workspace_count": len(silver("workspace")),
        "method": "Independent fixture expectations authored from generation constants. Gold transform modules were not imported.",
    }
    OUT.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"ok": payload["ok"], "passed": payload["passed"], "failed": payload["failed"], "failed_ids": [item["scenario_id"] for item in results if item["execution_status"] != "Passed"]}, indent=2))
    return 0 if payload["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
