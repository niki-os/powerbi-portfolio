"""Assessment-relative Inventory Hygiene diagnostic facts.

Classifications follow the approved unused, stale, and orphaned KPI contracts.
This module does not calculate scores.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path

from platform_intelligence.gold.consumption import (
    INACTIVITY_CLASSIFICATIONS,
    attributed_consumption,
    classification_rows,
    consumption_index,
    inactivity_for_item,
    last_maintenance,
    window_consumed_items,
)
from platform_intelligence.gold.kpis import (
    Silver,
    _activity_complete,
    _date,
    _dt,
    _event_available,
    _lifecycle_on,
    _shared_workspaces,
    _truncated_models,
)


AGE_BUCKETS = [
    {"age_bucket_key": "le_30", "age_bucket": "≤30 days", "age_bucket_sort": 1, "min_days": 0, "max_days": 30},
    {"age_bucket_key": "d31_60", "age_bucket": "31–60 days", "age_bucket_sort": 2, "min_days": 31, "max_days": 60},
    {"age_bucket_key": "d61_90", "age_bucket": "61–90 days", "age_bucket_sort": 3, "min_days": 61, "max_days": 90},
    {"age_bucket_key": "d91_180", "age_bucket": "91–180 days", "age_bucket_sort": 4, "min_days": 91, "max_days": 180},
    {"age_bucket_key": "d181_365", "age_bucket": "181–365 days", "age_bucket_sort": 5, "min_days": 181, "max_days": 365},
    {"age_bucket_key": "gt_365", "age_bucket": ">365 days", "age_bucket_sort": 6, "min_days": 366, "max_days": None},
    {"age_bucket_key": "unknown", "age_bucket": "Unknown", "age_bucket_sort": 7, "min_days": None, "max_days": None},
]

USAGE_CLASSIFICATIONS = [
    {"usage_classification_key": "eligible_used", "usage_classification": "Eligible and used", "usage_classification_sort": 1},
    {"usage_classification_key": "eligible_unused", "usage_classification": "Eligible and unused", "usage_classification_sort": 2},
    {"usage_classification_key": "new_content", "usage_classification": "New content not yet eligible", "usage_classification_sort": 3},
    {"usage_classification_key": "outside_scope", "usage_classification": "Outside KPI scope", "usage_classification_sort": 4},
    {"usage_classification_key": "insufficient_evidence", "usage_classification": "Insufficient evidence", "usage_classification_sort": 5},
]

OWNERSHIP_CLASSIFICATIONS = [
    {"ownership_classification_key": "valid_active_employee", "ownership_classification": "Valid active employee ownership", "ownership_classification_sort": 1},
    {"ownership_classification_key": "valid_approved_non_person", "ownership_classification": "Valid approved non-person ownership", "ownership_classification_sort": 2},
    {"ownership_classification_key": "confirmed_orphaned", "ownership_classification": "Confirmed orphaned content", "ownership_classification_sort": 3},
    {"ownership_classification_key": "insufficient_evidence", "ownership_classification": "Insufficient ownership evidence", "ownership_classification_sort": 4},
    {"ownership_classification_key": "outside_scope", "ownership_classification": "Outside KPI scope", "ownership_classification_sort": 5},
]

FRESHNESS_CLASSIFICATIONS = [
    {"freshness_classification_key": "fresh", "freshness_classification": "Fresh", "freshness_classification_sort": 1},
    {"freshness_classification_key": "stale", "freshness_classification": "Stale", "freshness_classification_sort": 2},
    {"freshness_classification_key": "insufficient_evidence", "freshness_classification": "Insufficient refresh evidence", "freshness_classification_sort": 3},
    {"freshness_classification_key": "not_refresh_dependent", "freshness_classification": "Not refresh dependent", "freshness_classification_sort": 4},
    {"freshness_classification_key": "missing_configuration", "freshness_classification": "Missing freshness configuration", "freshness_classification_sort": 5},
]

ITEM_TYPES = [
    {"item_type_key": "report", "item_type": "Report", "item_type_sort": 1, "unused_kpi_eligible_type": True, "orphan_kpi_eligible_type": True},
    {"item_type_key": "semantic_model", "item_type": "Semantic model", "item_type_sort": 2, "unused_kpi_eligible_type": True, "orphan_kpi_eligible_type": True},
]


def age_bucket_for(age_days: int | None) -> dict:
    if age_days is None or age_days < 0:
        return AGE_BUCKETS[-1]
    for bucket in AGE_BUCKETS:
        if bucket["min_days"] is None:
            continue
        if bucket["max_days"] is None and age_days >= bucket["min_days"]:
            return bucket
        if bucket["max_days"] is not None and bucket["min_days"] <= age_days <= bucket["max_days"]:
            return bucket
    return AGE_BUCKETS[-1]


def _assessment_key(assessment: date, version: str) -> str:
    return f"{assessment.isoformat()}|{version}"


def _runs(config: dict) -> list[dict]:
    return config.get("assessment_runs") or [
        {
            "assessment_date": day,
            "assessment_version": config["assessment_version"],
            "evidence_cutoff": config.get("publication_time"),
        }
        for day in config["assessment_dates"]
    ]


def _scoped(config: dict, run: dict) -> dict:
    scoped = dict(config)
    scoped["_assessment_run"] = run
    return scoped


def _workspace_map(silver: Silver, snap: str) -> dict[str, dict]:
    fabric = {row["workspace_id"]: row for row in silver.fabric if row.get("snapshot_date") == snap}
    rows = {}
    for row in silver.workspaces:
        if row.get("snapshot_date") != snap:
            continue
        overlay = fabric.get(row["workspace_id"]) or {}
        rows[row["workspace_id"]] = {
            **row,
            "workspace_type": overlay.get("workspace_type") or row.get("workspace_type"),
            "state": overlay.get("state") or row.get("state"),
        }
    return rows


def _owners_on(silver: Silver, item_id: str, assessment: date) -> list[dict]:
    rows = []
    for row in silver.ownership:
        if row.get("item_id") != item_id:
            continue
        start = _date(row.get("effective_from"))
        end = _date(row.get("effective_to"))
        if start and start <= assessment and (end is None or assessment <= end):
            rows.append(row)
    return rows


def _owner_validity(row: dict) -> str:
    kind = row.get("owner_kind")
    status = row.get("owner_status")
    if kind == "none" or status == "absent":
        return "confirmed_absence"
    if kind == "user" and status == "active":
        return "active_employee"
    if kind == "user" and status == "departed":
        return "departed_employee"
    if status == "disabled":
        return "disabled_identity"
    if kind == "service" and status == "active":
        return "approved_service"
    if kind == "group" and status == "active":
        return "approved_group"
    if kind in {"service", "group"}:
        return "unapproved_non_person"
    if not row.get("owner_principal_id") and kind not in {"none"}:
        return "missing_identity"
    return "unknown"


def _is_valid_owner(validity: str) -> bool:
    return validity in {"active_employee", "approved_service", "approved_group"}


def _is_invalid_owner(validity: str) -> bool:
    return validity in {"departed_employee", "disabled_identity", "confirmed_absence", "unapproved_non_person"}


def evaluate_ownership(owners: list[dict], in_scope: bool) -> dict:
    if not in_scope:
        return {
            "ownership_classification_key": "outside_scope",
            "ownership_evidence_status": "not_applicable",
            "orphan_classification": "outside_scope",
            "orphan_reason": "outside_kpi_scope",
            "valid_owner_count": 0,
            "active_employee_owner_count": 0,
            "approved_non_person_owner_count": 0,
            "invalid_owner_count": 0,
            "no_active_employee_owner": None,
            "official_orphan": False,
            "ownership_assessed": False,
        }
    if not owners:
        return {
            "ownership_classification_key": "insufficient_evidence",
            "ownership_evidence_status": "missing_ownership",
            "orphan_classification": "insufficient_evidence",
            "orphan_reason": "missing_ownership",
            "valid_owner_count": 0,
            "active_employee_owner_count": 0,
            "approved_non_person_owner_count": 0,
            "invalid_owner_count": 0,
            "no_active_employee_owner": True,
            "official_orphan": False,
            "ownership_assessed": False,
        }
    validities = [_owner_validity(row) for row in owners]
    valid = [value for value in validities if _is_valid_owner(value)]
    invalid = [value for value in validities if _is_invalid_owner(value)]
    unresolved = [value for value in validities if value not in valid and value not in invalid]
    active_employees = sum(1 for value in validities if value == "active_employee")
    approved_non_person = sum(1 for value in validities if value in {"approved_service", "approved_group"})
    if valid:
        classification = "valid_active_employee" if active_employees else "valid_approved_non_person"
        return {
            "ownership_classification_key": classification,
            "ownership_evidence_status": "resolved",
            "orphan_classification": "not_orphaned",
            "orphan_reason": "valid_owner",
            "valid_owner_count": len(valid),
            "active_employee_owner_count": active_employees,
            "approved_non_person_owner_count": approved_non_person,
            "invalid_owner_count": len(invalid),
            "no_active_employee_owner": active_employees == 0,
            "official_orphan": False,
            "ownership_assessed": True,
        }
    if unresolved:
        return {
            "ownership_classification_key": "insufficient_evidence",
            "ownership_evidence_status": "unresolved_owner_status",
            "orphan_classification": "insufficient_evidence",
            "orphan_reason": "unresolved_owner_status",
            "valid_owner_count": 0,
            "active_employee_owner_count": 0,
            "approved_non_person_owner_count": 0,
            "invalid_owner_count": len(invalid),
            "no_active_employee_owner": True,
            "official_orphan": False,
            "ownership_assessed": False,
        }
    reason = "owner_absent" if "confirmed_absence" in invalid else f"owner_{owners[0].get('owner_status')}"
    return {
        "ownership_classification_key": "confirmed_orphaned",
        "ownership_evidence_status": "resolved",
        "orphan_classification": "confirmed_orphaned",
        "orphan_reason": reason,
        "valid_owner_count": 0,
        "active_employee_owner_count": 0,
        "approved_non_person_owner_count": 0,
        "invalid_owner_count": len(invalid),
        "no_active_employee_owner": True,
        "official_orphan": True,
        "ownership_assessed": True,
    }


def _binding_history(silver: Silver, assessment: date) -> dict[str, list[dict]]:
    history: dict[str, list[dict]] = {}
    for report in silver.reports:
        if report.get("snapshot_date") and report["snapshot_date"] <= assessment.isoformat():
            history.setdefault(report["report_id"], []).append(report)
    for report_id, rows in history.items():
        history[report_id] = sorted(rows, key=lambda row: row["snapshot_date"])
    return history


def _bound_model(history: dict[str, list[dict]], report_id: str | None, event_day: date | None, assessment: date) -> str | None:
    rows = history.get(report_id or "", [])
    cutoff = (event_day or assessment).isoformat()
    latest = None
    for row in rows:
        if row["snapshot_date"] <= cutoff:
            latest = row
        else:
            break
    return None if not latest else latest.get("dataset_id")


def _used_models(views: list[dict], history: dict[str, list[dict]], assessment: date) -> set[str]:
    used = set()
    for event in views:
        if event.get("dataset_id"):
            used.add(event["dataset_id"])
        bound = _bound_model(history, event.get("report_id"), _date(event.get("creation_time")), assessment)
        if bound:
            used.add(bound)
    return used


def _available_views_through(silver: Silver, assessment: date, config: dict) -> list[dict]:
    rows = []
    for event in silver.activity:
        if event.get("operation") != "ViewReport":
            continue
        when = _date(event.get("creation_time"))
        if when and when <= assessment and _event_available(silver, event, config):
            rows.append(event)
    return rows


def _last_usage_maps(views: list[dict], history: dict[str, list[dict]], assessment: date) -> tuple[dict[str, str], dict[str, str]]:
    reports: dict[str, str] = {}
    models: dict[str, str] = {}
    for event in views:
        when = event.get("creation_time") or ""
        report_id = event.get("report_id")
        if report_id and when >= reports.get(report_id, ""):
            reports[report_id] = when
        model_ids = set()
        if event.get("dataset_id"):
            model_ids.add(event["dataset_id"])
        bound = _bound_model(history, report_id, _date(event.get("creation_time")), assessment)
        if bound:
            model_ids.add(bound)
        for model_id in model_ids:
            if when >= models.get(model_id, ""):
                models[model_id] = when
    return reports, models


def _usage_classification(
    *,
    in_scope: bool,
    deleted: bool,
    life: dict | None,
    created_day: date | None,
    age: int | None,
    complete: bool,
    used: bool,
    observation_days: int,
) -> tuple[str, bool, str]:
    if deleted or not in_scope:
        return "outside_scope", False, "outside_kpi_scope"
    if life is None or created_day is None or age is None or age < 0:
        return "insufficient_evidence", False, "missing_or_invalid_lifecycle"
    if age < observation_days:
        return "new_content", False, "new_content"
    if not complete:
        return "insufficient_evidence", False, "incomplete_activity_window"
    if used:
        return "eligible_used", True, "qualifying_usage"
    return "eligible_unused", True, "no_qualifying_usage"


def _latest_success(silver: Silver, model_id: str, as_of: datetime) -> dict | None:
    successes = [
        row
        for row in silver.refreshes
        if row.get("model_id") == model_id
        and row.get("status") == "Completed"
        and row.get("end_time")
        and _dt(row["end_time"])
        and _dt(row["end_time"]) <= as_of
    ]
    if not successes:
        return None
    return max(successes, key=lambda row: row["end_time"])


def _latest_attempt(silver: Silver, model_id: str, as_of: datetime) -> dict | None:
    attempts = [
        row
        for row in silver.refreshes
        if row.get("model_id") == model_id and row.get("end_time") and _dt(row["end_time"]) and _dt(row["end_time"]) <= as_of
    ]
    if not attempts:
        starts = [
            row
            for row in silver.refreshes
            if row.get("model_id") == model_id and row.get("start_time") and _dt(row["start_time"]) and _dt(row["start_time"]) <= as_of
        ]
        return max(starts, key=lambda row: row["start_time"]) if starts else None
    return max(attempts, key=lambda row: row.get("end_time") or row.get("start_time") or "")


def _freshness_row(silver: Silver, model: dict, assessment: date, truncated: set[str]) -> dict:
    requirement = silver.freshness.get(model["model_id"])
    as_of = datetime.fromisoformat(assessment.isoformat() + "T23:59:59+00:00")
    extracts = [
        row
        for row in silver.refresh_extracts
        if row.get("model_id") == model["model_id"] and row.get("snapshot_date") and row["snapshot_date"] <= assessment.isoformat()
    ]
    latest_success = _latest_success(silver, model["model_id"], as_of)
    latest_attempt = _latest_attempt(silver, model["model_id"], as_of)
    hours = None
    days = None
    if latest_success:
        hours = (as_of - _dt(latest_success["end_time"])).total_seconds() / 3600
        days = hours / 24
    if not requirement:
        classification = "missing_configuration"
        evidence = "missing_freshness_configuration"
        stale = False
        eligible = False
    elif not requirement.get("refresh_dependent"):
        classification = "not_refresh_dependent"
        evidence = "refresh_not_applicable"
        stale = False
        eligible = False
    elif not extracts:
        classification = "insufficient_evidence"
        evidence = "missing_refresh_history"
        stale = False
        eligible = False
    elif not latest_success:
        classification = "insufficient_evidence"
        evidence = "truncated_refresh_history" if model["model_id"] in truncated else "no_observed_successful_refresh"
        stale = False
        eligible = False
    else:
        eligible = True
        stale = hours > float(requirement["max_age_hours"])
        classification = "stale" if stale else "fresh"
        if latest_attempt and latest_attempt.get("status") == "Failed":
            evidence = "failed_refresh_after_success"
        elif latest_attempt and latest_attempt.get("status") not in {"Completed", "Failed", None}:
            evidence = "non_terminal_or_unknown_refresh"
        elif model["model_id"] in truncated:
            evidence = "truncated_refresh_history"
        else:
            evidence = "successful_refresh"
    return {
        "refresh_dependent": bool(requirement and requirement.get("refresh_dependent")),
        "freshness_class": None if not requirement else requirement.get("freshness_class"),
        "max_age_hours": None if not requirement else requirement.get("max_age_hours"),
        "last_successful_refresh_at": None if not latest_success else latest_success.get("end_time"),
        "hours_since_last_successful_refresh": hours,
        "days_since_last_successful_refresh": days,
        "freshness_classification_key": classification,
        "stale_status": stale,
        "refresh_evidence_status": evidence,
        "refresh_kpi_eligible": eligible,
        "last_refresh_status": None if not latest_attempt else latest_attempt.get("status"),
    }


def build_inventory_diagnostics(silver_dir: Path, config: dict) -> dict[str, list[dict]]:
    silver = Silver(silver_dir)
    inventory: list[dict] = []
    owners: list[dict] = []
    freshness_rows: list[dict] = []
    bindings: list[dict] = []
    workspaces_out: list[dict] = []
    attribution_rows: list[dict] = []
    observation_days = int(config["unused_observation_days"])

    for run in _runs(config):
        scoped = _scoped(config, run)
        assessment = date.fromisoformat(run["assessment_date"])
        version = run["assessment_version"]
        key = _assessment_key(assessment, version)
        snap = silver.snapshot_date(assessment)
        if not snap:
            continue
        workspace_map = _workspace_map(silver, snap)
        shared = {row["workspace_id"] for row in _shared_workspaces(silver, snap)}
        window_start = assessment - timedelta(days=observation_days - 1)
        complete = _activity_complete(silver, window_start, assessment, scoped)
        attributions = attributed_consumption(silver, assessment, scoped)
        viewed_reports, used_models = window_consumed_items(attributions, window_start, assessment)
        consumption_by_item = consumption_index(attributions)
        truncated = _truncated_models(silver, assessment)
        for row in attributions:
            attribution_rows.append(
                {
                    "assessment_date": assessment.isoformat(),
                    "assessment_version": version,
                    "assessment_key": key,
                    "evidence_cutoff": run.get("evidence_cutoff"),
                    "event_id": row.get("event_id"),
                    "creation_time": row.get("creation_time"),
                    "operation": row.get("operation"),
                    "item_id": row.get("item_id"),
                    "item_type": row.get("item_type"),
                    "attribution_method": row.get("attribution_method"),
                    "report_id": row.get("report_id"),
                    "dataset_id": row.get("dataset_id"),
                    "classification_version": scoped.get("activity_classification_version") or "kinfield-activity-ops-1",
                }
            )

        for workspace in workspace_map.values():
            workspaces_out.append(
                {
                    "assessment_date": assessment.isoformat(),
                    "assessment_version": version,
                    "assessment_key": key,
                    "assessment_workspace_key": f"{key}|{workspace['workspace_id']}",
                    "workspace_id": workspace["workspace_id"],
                    "workspace_name": workspace.get("workspace_name"),
                    "workspace_type": workspace.get("workspace_type"),
                    "workspace_state": workspace.get("state"),
                }
            )

        reports = [row for row in silver.reports if row.get("snapshot_date") == snap]
        models = [row for row in silver.models if row.get("snapshot_date") == snap]
        model_by_id = {row["model_id"]: row for row in models}
        items = [("report", row["report_id"], row.get("report_name"), row) for row in reports]
        items += [("semantic_model", row["model_id"], row.get("model_name"), row) for row in models]

        freshness_by_model = {}
        reports_by_model: dict[str, list[dict]] = {}
        for report in reports:
            if report.get("dataset_id"):
                reports_by_model.setdefault(report["dataset_id"], []).append(report)

        for model in models:
            workspace = workspace_map.get(model.get("workspace_id"), {})
            fresh = _freshness_row(silver, model, assessment, truncated)
            freshness_by_model[model["model_id"]] = fresh
            freshness_rows.append(
                {
                    "assessment_date": assessment.isoformat(),
                    "assessment_version": version,
                    "assessment_key": key,
                    "evidence_cutoff": run.get("evidence_cutoff"),
                    "model_id": model["model_id"],
                    "model_name": model.get("model_name"),
                    "workspace_id": model.get("workspace_id"),
                    "workspace_name": workspace.get("workspace_name"),
                    "assessment_workspace_key": f"{key}|{model.get('workspace_id')}",
                    "associated_report_count": len(reports_by_model.get(model["model_id"], [])),
                    **fresh,
                }
            )

        for report in reports:
            model = model_by_id.get(report.get("dataset_id")) if report.get("dataset_id") else None
            report_ws = workspace_map.get(report.get("workspace_id"), {})
            model_ws = workspace_map.get(model.get("workspace_id"), {}) if model else {}
            fresh = freshness_by_model.get(report.get("dataset_id"), {})
            if not report.get("dataset_id"):
                binding_status = "missing_binding"
            elif model is None:
                binding_status = "unresolved_binding"
            elif model.get("workspace_id") != report.get("workspace_id"):
                binding_status = "cross_workspace_binding"
            else:
                binding_status = "same_workspace_binding"
            bindings.append(
                {
                    "assessment_date": assessment.isoformat(),
                    "assessment_version": version,
                    "assessment_key": key,
                    "evidence_cutoff": run.get("evidence_cutoff"),
                    "binding_row_key": f"{key}|report|{report['report_id']}",
                    "report_id": report["report_id"],
                    "report_name": report.get("report_name"),
                    "report_workspace_id": report.get("workspace_id"),
                    "report_workspace_name": report_ws.get("workspace_name"),
                    "report_assessment_workspace_key": f"{key}|{report.get('workspace_id')}",
                    "model_id": report.get("dataset_id"),
                    "model_name": None if not model else model.get("model_name"),
                    "model_workspace_id": None if not model else model.get("workspace_id"),
                    "model_workspace_name": model_ws.get("workspace_name"),
                    "model_assessment_workspace_key": None if not model or not model.get("workspace_id") else f"{key}|{model.get('workspace_id')}",
                    "has_associated_report": True,
                    "binding_evidence_status": binding_status,
                    "last_successful_refresh_at": fresh.get("last_successful_refresh_at"),
                    "hours_since_last_successful_refresh": fresh.get("hours_since_last_successful_refresh"),
                    "days_since_last_successful_refresh": fresh.get("days_since_last_successful_refresh"),
                    "max_age_hours": fresh.get("max_age_hours"),
                    "freshness_class": fresh.get("freshness_class"),
                    "freshness_classification_key": fresh.get("freshness_classification_key"),
                    "stale_status": fresh.get("stale_status"),
                    "refresh_evidence_status": fresh.get("refresh_evidence_status"),
                }
            )

        for model in models:
            if reports_by_model.get(model["model_id"]):
                continue
            workspace = workspace_map.get(model.get("workspace_id"), {})
            fresh = freshness_by_model[model["model_id"]]
            bindings.append(
                {
                    "assessment_date": assessment.isoformat(),
                    "assessment_version": version,
                    "assessment_key": key,
                    "evidence_cutoff": run.get("evidence_cutoff"),
                    "binding_row_key": f"{key}|unbound|{model['model_id']}",
                    "report_id": None,
                    "report_name": "No associated report",
                    "report_workspace_id": None,
                    "report_workspace_name": None,
                    "report_assessment_workspace_key": None,
                    "model_id": model["model_id"],
                    "model_name": model.get("model_name"),
                    "model_workspace_id": model.get("workspace_id"),
                    "model_workspace_name": workspace.get("workspace_name"),
                    "model_assessment_workspace_key": None if not model.get("workspace_id") else f"{key}|{model.get('workspace_id')}",
                    "has_associated_report": False,
                    "binding_evidence_status": "no_associated_report",
                    "last_successful_refresh_at": fresh.get("last_successful_refresh_at"),
                    "hours_since_last_successful_refresh": fresh.get("hours_since_last_successful_refresh"),
                    "days_since_last_successful_refresh": fresh.get("days_since_last_successful_refresh"),
                    "max_age_hours": fresh.get("max_age_hours"),
                    "freshness_class": fresh.get("freshness_class"),
                    "freshness_classification_key": fresh.get("freshness_classification_key"),
                    "stale_status": fresh.get("stale_status"),
                    "refresh_evidence_status": fresh.get("refresh_evidence_status"),
                }
            )

        for kind, item_id, item_name, item in items:
            workspace = workspace_map.get(item.get("workspace_id"), {})
            in_shared = item.get("workspace_id") in shared
            life = _lifecycle_on(silver, item_id, assessment)
            created_at = None if not life else life.get("created_at")
            created_day = _date(created_at)
            deleted_at = None if not life else life.get("deleted_at")
            deleted_day = _date(deleted_at)
            deleted = bool(deleted_day and deleted_day <= assessment)
            age = None if created_day is None else (assessment - created_day).days
            bucket = age_bucket_for(age)
            used = item_id in viewed_reports if kind == "report" else item_id in used_models
            usage_key, unused_eligible, usage_reason = _usage_classification(
                in_scope=in_shared,
                deleted=deleted,
                life=life,
                created_day=created_day,
                age=age,
                complete=complete,
                used=used,
                observation_days=observation_days,
            )
            inactivity = inactivity_for_item(
                silver=silver,
                config=scoped,
                assessment=assessment,
                item_id=item_id,
                created_day=created_day,
                attributions=consumption_by_item.get(item_id, []),
            )
            last_usage = inactivity["last_qualifying_consumption_at"]
            days_since_usage = inactivity["exact_inactivity_age_days"]
            maintenance_at = last_maintenance(silver, item_id, assessment, scoped)
            owner_rows = _owners_on(silver, item_id, assessment)
            ownership = evaluate_ownership(owner_rows, in_shared and not deleted)
            if deleted:
                lifecycle_status = "deleted"
            elif created_day and age is not None and age < observation_days:
                lifecycle_status = "newly_created"
            elif life is None:
                lifecycle_status = "unknown"
            else:
                lifecycle_status = life.get("lifecycle_status") or "active"
            evidence_parts = []
            if life is None or created_day is None:
                evidence_parts.append("lifecycle")
            if usage_key == "insufficient_evidence" and usage_reason == "incomplete_activity_window":
                evidence_parts.append("activity")
            if ownership["ownership_evidence_status"] in {"missing_ownership", "unresolved_owner_status"}:
                evidence_parts.append("ownership")
            inventory.append(
                {
                    "assessment_date": assessment.isoformat(),
                    "assessment_version": version,
                    "assessment_key": key,
                    "evidence_cutoff": run.get("evidence_cutoff"),
                    "assessment_item_key": f"{key}|{item_id}",
                    "item_id": item_id,
                    "item_name": item_name,
                    "item_type_key": kind,
                    "item_type": "Report" if kind == "report" else "Semantic model",
                    "workspace_id": item.get("workspace_id"),
                    "workspace_name": workspace.get("workspace_name"),
                    "workspace_type": workspace.get("workspace_type"),
                    "workspace_state": workspace.get("state"),
                    "assessment_workspace_key": f"{key}|{item.get('workspace_id')}",
                    "created_at": created_at,
                    "deleted_at": deleted_at,
                    "lifecycle_status": lifecycle_status,
                    "item_age_days": age,
                    "age_bucket_key": bucket["age_bucket_key"],
                    "age_bucket": bucket["age_bucket"],
                    "age_bucket_sort": bucket["age_bucket_sort"],
                    "unused_kpi_in_scope": in_shared and not deleted,
                    "unused_kpi_eligible": unused_eligible,
                    "usage_classification_key": usage_key,
                    "usage_reason": usage_reason,
                    "qualifying_usage_in_window": used if unused_eligible or usage_key == "new_content" else None,
                    "activity_window_complete": complete,
                    "last_qualifying_usage_at": last_usage,
                    "days_since_last_qualifying_usage": days_since_usage,
                    "never_used_claim_supported": inactivity["never_consumed"],
                    "last_qualifying_consumption_at": inactivity["last_qualifying_consumption_at"],
                    "last_qualifying_consumption_operation": inactivity["last_qualifying_consumption_operation"],
                    "consumption_attribution_method": inactivity["consumption_attribution_method"],
                    "last_maintenance_activity_at": maintenance_at,
                    "exact_inactivity_age_days": inactivity["exact_inactivity_age_days"],
                    "minimum_confirmed_inactivity_age_days": inactivity["minimum_confirmed_inactivity_age_days"],
                    "inactivity_classification_key": inactivity["inactivity_classification_key"],
                    "inactivity_classification": inactivity["inactivity_classification"],
                    "inactivity_classification_sort": inactivity["inactivity_classification_sort"],
                    "inactivity_evidence_classification": inactivity["inactivity_evidence_classification"],
                    "never_consumed": inactivity["never_consumed"],
                    "consumption_observation_coverage": inactivity["consumption_observation_coverage"],
                    "unused_definition_version": scoped.get("unused_definition_version") or "kinfield-unused-2",
                    "activity_classification_version": scoped.get("activity_classification_version") or "kinfield-activity-ops-1",
                    **ownership,
                    "evidence_completeness": "complete" if not evidence_parts else "insufficient_" + "_".join(evidence_parts),
                    "snapshot_date": snap,
                }
            )
            if owner_rows:
                for owner in owner_rows:
                    validity = _owner_validity(owner)
                    owners.append(
                        {
                            "assessment_date": assessment.isoformat(),
                            "assessment_version": version,
                            "assessment_key": key,
                            "item_id": item_id,
                            "item_type_key": kind,
                            "assessment_workspace_key": f"{key}|{item.get('workspace_id')}",
                            "owner_principal_id": owner.get("owner_principal_id"),
                            "owner_kind": owner.get("owner_kind"),
                            "owner_status": owner.get("owner_status"),
                            "owner_validity": validity,
                            "effective_from": owner.get("effective_from"),
                            "effective_to": owner.get("effective_to"),
                            "is_valid_owner": _is_valid_owner(validity),
                            "is_active_employee_owner": validity == "active_employee",
                            "is_approved_non_person_owner": validity in {"approved_service", "approved_group"},
                        }
                    )
            else:
                owners.append(
                    {
                        "assessment_date": assessment.isoformat(),
                        "assessment_version": version,
                        "assessment_key": key,
                        "item_id": item_id,
                        "item_type_key": kind,
                        "assessment_workspace_key": f"{key}|{item.get('workspace_id')}",
                        "owner_principal_id": None,
                        "owner_kind": None,
                        "owner_status": None,
                        "owner_validity": "missing_ownership",
                        "effective_from": None,
                        "effective_to": None,
                        "is_valid_owner": False,
                        "is_active_employee_owner": False,
                        "is_approved_non_person_owner": False,
                    }
                )

    usage_labels = {row["usage_classification_key"]: row["usage_classification"] for row in USAGE_CLASSIFICATIONS}
    ownership_labels = {row["ownership_classification_key"]: row["ownership_classification"] for row in OWNERSHIP_CLASSIFICATIONS}
    freshness_labels = {row["freshness_classification_key"]: row["freshness_classification"] for row in FRESHNESS_CLASSIFICATIONS}
    for row in inventory:
        row["usage_classification"] = usage_labels[row["usage_classification_key"]]
        row["ownership_classification"] = ownership_labels[row["ownership_classification_key"]]
    for row in freshness_rows:
        row["freshness_classification"] = freshness_labels[row["freshness_classification_key"]]
    for row in bindings:
        key = row.get("freshness_classification_key")
        row["freshness_classification"] = freshness_labels.get(key) if key else None

    return {
        "DimAgeBucket": AGE_BUCKETS,
        "DimInactivityClassification": INACTIVITY_CLASSIFICATIONS,
        "DimActivityOperation": classification_rows(),
        "DimUsageClassification": USAGE_CLASSIFICATIONS,
        "DimOwnershipClassification": OWNERSHIP_CLASSIFICATIONS,
        "DimFreshnessClassification": FRESHNESS_CLASSIFICATIONS,
        "DimItemType": ITEM_TYPES,
        "DimAssessmentWorkspace": workspaces_out,
        "FactInventoryItem": inventory,
        "FactItemOwner": owners,
        "FactModelFreshness": freshness_rows,
        "FactReportModelBinding": bindings,
        "FactConsumptionAttribution": attribution_rows,
    }
