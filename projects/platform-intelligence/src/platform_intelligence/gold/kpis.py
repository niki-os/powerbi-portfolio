"""Calculate the 22 approved KPI actuals from Silver tables. No scores."""

from __future__ import annotations

import json
import math
from datetime import date, datetime, timedelta
from pathlib import Path

import pyarrow.parquet as pq


def _rows(path: Path) -> list[dict]:
    table = pq.read_table(path)
    if table.num_rows == 0 or table.column_names == ["_empty"]:
        return []
    return table.to_pylist()


def _date(value: str | None) -> date | None:
    if not value:
        return None
    return date.fromisoformat(value[:10])


def _dt(value: str | None) -> datetime | None:
    if not value:
        return None
    text = value.replace("Z", "+00:00")
    return datetime.fromisoformat(text)


def _month_start(day: date) -> date:
    return day.replace(day=1)


def _ratio(numerator: float, denominator: float) -> float | None:
    if denominator == 0:
        return None
    return numerator / denominator


def _half_away(value: float) -> int:
    if value >= 0:
        return int(math.floor(value + 0.5))
    return int(math.ceil(value - 0.5))


class Silver:
    def __init__(self, silver_dir: Path):
        self.dir = silver_dir
        self.documents = json.loads((silver_dir / "documents.json").read_text(encoding="utf-8"))
        self.workspaces = _rows(silver_dir / "workspace_snapshot.parquet")
        self.reports = _rows(silver_dir / "report_snapshot.parquet")
        self.models = _rows(silver_dir / "model_snapshot.parquet")
        self.fabric = _rows(silver_dir / "fabric_workspace_snapshot.parquet")
        self.capacities = _rows(silver_dir / "capacity_snapshot.parquet")
        self.users = _rows(silver_dir / "user_snapshot.parquet")
        self.licenses = _rows(silver_dir / "license_detail.parquet")
        self.access = _rows(silver_dir / "access_assignment.parquet")
        self.access_extracts = _rows(silver_dir / "access_extract.parquet")
        self.activity = _rows(silver_dir / "activity_event.parquet")
        self.refreshes = _rows(silver_dir / "refresh_attempt.parquet")
        self.refresh_extracts = _rows(silver_dir / "refresh_extract.parquet")
        self.ownership = _rows(silver_dir / "ownership.parquet")
        self.permissions = _rows(silver_dir / "item_permission.parquet")
        self.freshness = {row["model_id"]: row for row in _rows(silver_dir / "freshness_requirement.parquet")}
        self.architecture = {row["model_id"]: row["architecture_class"] for row in _rows(silver_dir / "gateway_architecture.parquet")}
        self.gateway_intervals = _rows(silver_dir / "gateway_interval.parquet")
        self.incidents = _rows(silver_dir / "incident.parquet")
        self.capacity_hours = _rows(silver_dir / "capacity_hour.parquet")
        self.license_spend = _rows(silver_dir / "license_expenditure.parquet")
        self.capacity_spend = _rows(silver_dir / "capacity_expenditure.parquet")
        self.workloads = _rows(silver_dir / "workload_requirement.parquet")
        self.exceptions = _rows(silver_dir / "governance_exception.parquet")
        self.external_admins = _rows(silver_dir / "approved_external_admin.parquet")
        self.lifecycle = _rows(silver_dir / "content_lifecycle.parquet")
        self.coverage_days = {row["activity_date"]: row for row in _rows(silver_dir / "activity_coverage_day.parquet")}
        self.policy = self.documents.get("supplementary.governance_policy", {})
        self.adoption = self.documents.get("supplementary.adoption_targets", {})

    def snapshot_date(self, assessment: date) -> str | None:
        dates = sorted({row["snapshot_date"] for row in self.workspaces if row.get("snapshot_date") and row["snapshot_date"] <= assessment.isoformat()})
        return dates[-1] if dates else None


def calculate(silver_dir: Path, config: dict) -> tuple[list[dict], list[dict], list[dict]]:
    silver = Silver(silver_dir)
    kpi_rows: list[dict] = []
    contributions: list[dict] = []
    coverage_rows: list[dict] = []
    runs = config.get("assessment_runs") or [
        {"assessment_date": day, "assessment_version": config["assessment_version"], "evidence_cutoff": config["publication_time"]}
        for day in config["assessment_dates"]
    ]
    for run in runs:
        scoped = dict(config)
        scoped["_assessment_run"] = run
        assessment = date.fromisoformat(run["assessment_date"])
        for result, contribs, coverage in _assess(silver, scoped, assessment):
            kpi_rows.append(result)
            contributions.extend(contribs)
            coverage_rows.append(coverage)
    return kpi_rows, contributions, coverage_rows


def _assess(silver: Silver, config: dict, assessment: date) -> list[tuple[dict, list[dict], dict]]:
    snap = silver.snapshot_date(assessment)
    results = []
    calculators = [
        unused_content,
        stale_content,
        orphaned_content,
        individual_access,
        personal_sharing,
        noncompliant_workspace,
        elevated_access,
        refresh_failure,
        long_running,
        model_reuse,
        gateway_dependency,
        incident_frequency,
        gateway_availability,
        capacity_throttling,
        active_users,
        endorsed_consumption,
        consumption_ratio,
        concentration,
        cost_per_user,
        unused_capacity_cost,
        utilization_efficiency,
        workload_alignment,
    ]
    for calculator in calculators:
        results.append(calculator(silver, config, assessment, snap))
    return results


def _run(config) -> dict:
    return config.get("_assessment_run") or {
        "assessment_version": config["assessment_version"],
        "evidence_cutoff": config.get("publication_time"),
    }


def _result(config, assessment, kpi_id, unit, status, actual, numerator, denominator, eligible, excluded, unknown, coverage, explanation, official):
    run = _run(config)
    return {
        "kpi_id": kpi_id,
        "assessment_date": assessment.isoformat(),
        "assessment_version": run["assessment_version"],
        "evidence_cutoff": run.get("evidence_cutoff"),
        "restatement_reason": run.get("restatement_reason"),
        "supersedes": run.get("supersedes"),
        "actual_value": actual,
        "unit": unit,
        "numerator": numerator,
        "denominator": denominator,
        "eligible_population": eligible,
        "excluded_population": excluded,
        "unknown_population": unknown,
        "evidence_coverage": coverage,
        "evidence_status": status,
        "official_eligible": official,
        "policy_version": config["policy_version"],
        "explanation": explanation,
    }


def _contrib(config, assessment, kpi_id, entity_id, entity_type, role, reason):
    return {
        "kpi_id": kpi_id,
        "assessment_date": assessment.isoformat(),
        "assessment_version": _run(config)["assessment_version"],
        "entity_id": entity_id,
        "entity_type": entity_type,
        "contribution_role": role,
        "reason_code": reason,
    }


def _coverage(config, assessment, kpi_id, status, coverage, detail):
    return {
        "kpi_id": kpi_id,
        "assessment_date": assessment.isoformat(),
        "assessment_version": _run(config)["assessment_version"],
        "evidence_status": status,
        "evidence_coverage": coverage,
        "detail": detail,
    }


def _pack(config, assessment, kpi_id, unit, status, actual, numerator, denominator, eligible, excluded, unknown, coverage, explanation, official, contribs, detail):
    return (
        _result(config, assessment, kpi_id, unit, status, actual, numerator, denominator, eligible, excluded, unknown, coverage, explanation, official),
        contribs,
        _coverage(config, assessment, kpi_id, status, coverage, detail),
    )


def _shared_workspaces(silver: Silver, snap: str) -> list[dict]:
    fabric = {row["workspace_id"]: row for row in silver.fabric if row.get("snapshot_date") == snap}
    rows = []
    for row in silver.workspaces:
        if row.get("snapshot_date") != snap:
            continue
        kind = (fabric.get(row["workspace_id"]) or row).get("workspace_type") or row.get("workspace_type")
        state = (fabric.get(row["workspace_id"]) or row).get("state") or row.get("state")
        if kind == "Personal" or state == "Deleted":
            continue
        rows.append({**row, "workspace_type": kind, "state": state, "capacity_id": (fabric.get(row["workspace_id"]) or row).get("capacity_id")})
    return rows


def _personal_workspaces(silver: Silver, snap: str) -> list[dict]:
    fabric = {row["workspace_id"]: row for row in silver.fabric if row.get("snapshot_date") == snap}
    rows = []
    for row in silver.workspaces:
        if row.get("snapshot_date") != snap:
            continue
        kind = (fabric.get(row["workspace_id"]) or row).get("workspace_type") or row.get("workspace_type")
        if kind == "Personal":
            rows.append(row)
    return rows


def _cutoff(config) -> str:
    return _run(config).get("evidence_cutoff") or "9999-12-31T00:00:00Z"


def _day_available(silver: Silver, day: date, config) -> bool:
    row = silver.coverage_days.get(day.isoformat())
    if not row or not row.get("covered"):
        return False
    available = row.get("available_at")
    return not available or available <= _cutoff(config)


def _activity_complete(silver: Silver, start: date, end: date, config) -> bool:
    cursor = start
    while cursor <= end:
        if not _day_available(silver, cursor, config):
            return False
        cursor += timedelta(days=1)
    return True


def _event_available(silver: Silver, event: dict, config) -> bool:
    when = _date(event.get("creation_time"))
    return bool(when and _day_available(silver, when, config))


def _views(silver: Silver, start: date, end: date, config) -> list[dict]:
    rows = []
    for event in silver.activity:
        if event.get("operation") != "ViewReport":
            continue
        when = _date(event.get("creation_time"))
        if when and start <= when <= end and _event_available(silver, event, config):
            rows.append(event)
    return rows


def _lifecycle_on(silver: Silver, content_id: str, assessment: date) -> dict | None:
    rows = []
    for row in silver.lifecycle:
        if row.get("content_id") != content_id:
            continue
        start = _date(row.get("effective_from"))
        end = _date(row.get("effective_to"))
        if start and start <= assessment and (end is None or assessment <= end):
            rows.append(row)
    if not rows:
        return None
    return sorted(rows, key=lambda row: row.get("effective_from") or "")[-1]


def unused_content(silver, config, assessment, snap):
    kpi = "unused_content_rate"
    window_start = assessment - timedelta(days=config["unused_observation_days"] - 1)
    complete = _activity_complete(silver, window_start, assessment, config)
    shared = {row["workspace_id"] for row in _shared_workspaces(silver, snap)}
    reports = [row for row in silver.reports if row.get("snapshot_date") == snap and row.get("workspace_id") in shared]
    models = [row for row in silver.models if row.get("snapshot_date") == snap and row.get("workspace_id") in shared]
    views = _views(silver, window_start, assessment, config)
    viewed_reports = {row.get("report_id") for row in views}
    binding_by_report = {}
    for report in silver.reports:
        if report.get("snapshot_date") and report["snapshot_date"] <= assessment.isoformat():
            binding_by_report.setdefault(report["report_id"], []).append(report)
    used_models = set()
    for event in views:
        if event.get("dataset_id"):
            used_models.add(event["dataset_id"])
        history = [row for row in binding_by_report.get(event.get("report_id"), []) if row["snapshot_date"] <= (_date(event["creation_time"]) or assessment).isoformat()]
        if history:
            latest = sorted(history, key=lambda row: row["snapshot_date"])[-1]
            if latest.get("dataset_id"):
                used_models.add(latest["dataset_id"])
    contribs = []
    unused = eligible = new = insufficient = 0
    for item, item_id, kind in (
        [(row, row["report_id"], "report") for row in reports]
        + [(row, row["model_id"], "semantic_model") for row in models]
    ):
        life = _lifecycle_on(silver, item_id, assessment)
        if life is None or not life.get("created_at"):
            insufficient += 1
            contribs.append(_contrib(config, assessment, kpi, item_id, kind, "unknown", "missing_lifecycle_evidence"))
            continue
        deleted = _date(life.get("deleted_at"))
        if deleted and deleted <= assessment:
            contribs.append(_contrib(config, assessment, kpi, item_id, kind, "excluded", "deleted_content"))
            continue
        created_day = _date(life.get("created_at"))
        if created_day is None:
            insufficient += 1
            contribs.append(_contrib(config, assessment, kpi, item_id, kind, "unknown", "missing_lifecycle_evidence"))
            continue
        age = (assessment - created_day).days
        if age < config["unused_observation_days"]:
            new += 1
            contribs.append(_contrib(config, assessment, kpi, item_id, kind, "excluded", "new_content"))
            continue
        if not complete:
            insufficient += 1
            contribs.append(_contrib(config, assessment, kpi, item_id, kind, "unknown", "incomplete_activity_window"))
            continue
        eligible += 1
        used = item_id in viewed_reports if kind == "report" else item_id in used_models
        if not used:
            unused += 1
            contribs.append(_contrib(config, assessment, kpi, item_id, kind, "numerator", "no_qualifying_usage"))
        else:
            contribs.append(_contrib(config, assessment, kpi, item_id, kind, "denominator", "qualifying_usage"))
    if not complete:
        return _pack(config, assessment, kpi, "ratio", "insufficient", None, unused, eligible, eligible, new, insufficient, 0.0, "The 90-day activity window is incomplete, so unused status is not assigned.", False, contribs, "missing activity day in the 90-day window")
    if insufficient:
        coverage = _ratio(eligible, eligible + insufficient) or 0.0
        return _pack(config, assessment, kpi, "ratio", "insufficient", None, unused, eligible, eligible, new, insufficient, coverage, "Missing lifecycle evidence is not treated as a confirmed creation date.", False, contribs, "lifecycle coverage")
    actual = _ratio(unused, eligible)
    status = "not_applicable" if eligible == 0 else "available"
    return _pack(config, assessment, kpi, "ratio", status, actual, unused, eligible, eligible, new, insufficient, 1.0, "Unused eligible items divided by eligible items aged at least 90 days.", status == "available", contribs, "complete 90-day activity window")


def stale_content(silver, config, assessment, snap):
    kpi = "stale_content_rate"
    models = [row for row in silver.models if row.get("snapshot_date") == snap]
    as_of = datetime.fromisoformat(assessment.isoformat() + "T23:59:59+00:00")
    contribs = []
    stale = eligible = excluded = unknown = 0
    for model in models:
        requirement = silver.freshness.get(model["model_id"])
        if not requirement or not requirement.get("refresh_dependent"):
            excluded += 1
            contribs.append(_contrib(config, assessment, kpi, model["model_id"], "semantic_model", "excluded", "not_refresh_dependent"))
            continue
        extracts = [row for row in silver.refresh_extracts if row.get("model_id") == model["model_id"] and row.get("snapshot_date") and row["snapshot_date"] <= assessment.isoformat()]
        if not extracts:
            unknown += 1
            contribs.append(_contrib(config, assessment, kpi, model["model_id"], "semantic_model", "unknown", "missing_refresh_history"))
            continue
        successes = [
            row for row in silver.refreshes
            if row.get("model_id") == model["model_id"] and row.get("status") == "Completed" and row.get("end_time") and _dt(row["end_time"]) and _dt(row["end_time"]) <= as_of
        ]
        if not successes:
            unknown += 1
            contribs.append(_contrib(config, assessment, kpi, model["model_id"], "semantic_model", "unknown", "no_successful_refresh"))
            continue
        latest = max(successes, key=lambda row: row["end_time"])
        age_hours = (as_of - _dt(latest["end_time"])).total_seconds() / 3600
        eligible += 1
        if age_hours > float(requirement["max_age_hours"]):
            stale += 1
            contribs.append(_contrib(config, assessment, kpi, model["model_id"], "semantic_model", "numerator", "stale_success"))
        else:
            contribs.append(_contrib(config, assessment, kpi, model["model_id"], "semantic_model", "denominator", "fresh_success"))
    population = eligible + unknown
    coverage = _ratio(eligible, population) or 0.0
    if eligible == 0:
        status = "insufficient" if unknown else "not_applicable"
        return _pack(config, assessment, kpi, "ratio", status, None, stale, eligible, eligible, excluded, unknown, coverage, "No refresh-dependent model had readable complete history.", False, contribs, "refresh evidence")
    status = "available" if unknown == 0 else "available"
    official = unknown == 0
    if unknown:
        status = "insufficient"
        official = False
    return _pack(config, assessment, kpi, "ratio", status, _ratio(stale, eligible), stale, eligible, eligible, excluded, unknown, coverage, "Stale refresh-dependent models divided by models with complete refresh history.", official, contribs, "freshness allowance from the supplementary requirement")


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


def _owner_on(silver: Silver, item_id: str, assessment: date) -> dict | None:
    rows = _owners_on(silver, item_id, assessment)
    if not rows:
        return None
    return sorted(rows, key=lambda row: row.get("effective_from") or "")[-1]


def _owner_is_valid(owner: dict) -> bool:
    return owner.get("owner_status") == "active" and owner.get("owner_kind") in {"user", "service", "group"}


def _owner_is_invalid(owner: dict) -> bool:
    return owner.get("owner_status") in {"departed", "disabled", "absent"} or owner.get("owner_kind") == "none"


def orphaned_content(silver, config, assessment, snap):
    kpi = "orphaned_content_rate"
    shared = {row["workspace_id"] for row in _shared_workspaces(silver, snap)}
    items = [("report", row["report_id"]) for row in silver.reports if row.get("snapshot_date") == snap and row.get("workspace_id") in shared]
    items += [("semantic_model", row["model_id"]) for row in silver.models if row.get("snapshot_date") == snap and row.get("workspace_id") in shared]
    contribs = []
    orphaned = eligible = unknown = 0
    for kind, item_id in items:
        owners = _owners_on(silver, item_id, assessment)
        if not owners:
            unknown += 1
            contribs.append(_contrib(config, assessment, kpi, item_id, kind, "unknown", "missing_ownership"))
            continue
        if any(_owner_is_valid(owner) for owner in owners):
            eligible += 1
            contribs.append(_contrib(config, assessment, kpi, item_id, kind, "denominator", "valid_owner"))
            continue
        if any(not _owner_is_valid(owner) and not _owner_is_invalid(owner) for owner in owners):
            unknown += 1
            contribs.append(_contrib(config, assessment, kpi, item_id, kind, "unknown", "unresolved_owner_status"))
            continue
        eligible += 1
        orphaned += 1
        status = owners[0].get("owner_status")
        contribs.append(_contrib(config, assessment, kpi, item_id, kind, "numerator", f"owner_{status}"))
    coverage = _ratio(eligible, eligible + unknown) or 0.0
    if unknown:
        return _pack(config, assessment, kpi, "ratio", "insufficient", _ratio(orphaned, eligible), orphaned, eligible, eligible, 0, unknown, coverage, "Missing ownership stays out of the orphan rate and blocks an official actual.", False, contribs, "ownership registry")
    status = "not_applicable" if eligible == 0 else "available"
    return _pack(config, assessment, kpi, "ratio", status, _ratio(orphaned, eligible), orphaned, eligible, eligible, 0, unknown, coverage, "Orphaned items divided by items with resolved ownership.", status == "available", contribs, "ownership registry")


def _exception(silver, workspace_id, kind, assessment: date) -> bool:
    for row in silver.exceptions:
        if row.get("workspace_id") != workspace_id or row.get("exception_type") != kind:
            continue
        if row.get("approval_status") != "approved":
            continue
        start = _date(row.get("effective_from"))
        end = _date(row.get("effective_to"))
        if start and start <= assessment and (end is None or assessment <= end):
            return True
    return False


def _approved_external(silver, workspace_id, principal_id, assessment: date) -> bool:
    for row in silver.external_admins:
        if row.get("workspace_id") != workspace_id or row.get("principal_id") != principal_id:
            continue
        start = _date(row.get("effective_from")) or date(2026, 4, 1)
        end = _date(row.get("effective_to"))
        if start <= assessment and (end is None or assessment <= end):
            return True
    return False


def _permission_rows(silver, workspace_id, item_id, assessment: date) -> list[dict]:
    rows = []
    for row in silver.permissions:
        if row.get("workspace_id") != workspace_id or row.get("item_id") != item_id:
            continue
        start = _date(row.get("effective_from"))
        end = _date(row.get("effective_to"))
        if start and start <= assessment and (end is None or assessment <= end):
            rows.append(row)
    return rows


def _access_present(silver, snap, workspace_id) -> bool:
    return any(row.get("snapshot_date") == snap and row.get("workspace_id") == workspace_id for row in silver.access_extracts)


def individual_access(silver, config, assessment, snap):
    kpi = "individual_access_policy_violation_rate"
    limit = int(silver.policy.get("max_direct_users") or 0)
    workspaces = _shared_workspaces(silver, snap)
    contribs = []
    violating = eligible = excluded = unknown = 0
    for workspace in workspaces:
        workspace_id = workspace["workspace_id"]
        if _exception(silver, workspace_id, "direct_user_limit", assessment):
            excluded += 1
            contribs.append(_contrib(config, assessment, kpi, workspace_id, "workspace", "excluded", "approved_exception"))
            continue
        if not _access_present(silver, snap, workspace_id):
            unknown += 1
            contribs.append(_contrib(config, assessment, kpi, workspace_id, "workspace", "unknown", "missing_access_extract"))
            continue
        direct = [
            row for row in silver.access
            if row.get("snapshot_date") == snap and row.get("workspace_id") == workspace_id and row.get("evidence") == "workspace_access"
            and row.get("principal_type") == "User" and row.get("access_right") in {"Member", "Contributor", "Viewer"}
        ]
        eligible += 1
        if len(direct) > limit:
            violating += 1
            contribs.append(_contrib(config, assessment, kpi, workspace_id, "workspace", "numerator", "direct_user_limit"))
        else:
            contribs.append(_contrib(config, assessment, kpi, workspace_id, "workspace", "denominator", "within_direct_user_limit"))
    missing_share = _ratio(unknown, len(workspaces)) or 0.0
    coverage = _ratio(eligible, eligible + unknown) or 0.0
    if missing_share > config["access_missing_limit"]:
        return _pack(config, assessment, kpi, "ratio", "unavailable", None, violating, eligible, eligible, excluded, unknown, coverage, "More than 10 percent of shared workspaces lack an access extract.", False, contribs, "access coverage")
    status = "available" if eligible else "not_applicable"
    return _pack(config, assessment, kpi, "ratio", status, _ratio(violating, eligible), violating, eligible, eligible, excluded, unknown, coverage, "Shared workspaces over the configured direct-user limit.", status == "available", contribs, f"max_direct_users={limit}")


def personal_sharing(silver, config, assessment, snap):
    kpi = "personal_workspace_sharing_rate"
    workspaces = _personal_workspaces(silver, snap)
    contribs = []
    shared_count = eligible = excluded = unknown = 0
    reports = [row for row in silver.reports if row.get("snapshot_date") == snap]
    for workspace in workspaces:
        workspace_id = workspace["workspace_id"]
        if _exception(silver, workspace_id, "personal_sharing", assessment):
            excluded += 1
            contribs.append(_contrib(config, assessment, kpi, workspace_id, "workspace", "excluded", "approved_sharing_exception"))
            continue
        if not _access_present(silver, snap, workspace_id):
            unknown += 1
            contribs.append(_contrib(config, assessment, kpi, workspace_id, "workspace", "unknown", "missing_access_extract"))
            continue
        workspace_reports = [row for row in reports if row.get("workspace_id") == workspace_id]
        missing_permission = False
        for report in workspace_reports:
            observed = _permission_rows(silver, workspace_id, report.get("report_id"), assessment)
            if not report.get("users_observed") and not observed:
                missing_permission = True
        if missing_permission:
            unknown += 1
            contribs.append(_contrib(config, assessment, kpi, workspace_id, "workspace", "unknown", "missing_item_permission_evidence"))
            continue
        owners = {
            row.get("principal_id")
            for row in silver.access
            if row.get("snapshot_date") == snap and row.get("workspace_id") == workspace_id and row.get("evidence") == "workspace_access" and row.get("access_right") == "Admin"
        }
        non_owner_access = any(
            row.get("snapshot_date") == snap and row.get("workspace_id") == workspace_id and row.get("evidence") == "workspace_access"
            and row.get("principal_id") not in owners and row.get("access_right") in {"Admin", "Member", "Contributor", "Viewer"}
            for row in silver.access
        )
        non_owner_item = any(
            row.get("snapshot_date") == snap and row.get("workspace_id") == workspace_id and row.get("evidence") == "scan_item_user"
            and row.get("principal_id") not in owners and row.get("access_right") not in {None, "Owner"}
            for row in silver.access
        ) or any(
            row.get("workspace_id") == workspace_id
            and row.get("observation_kind") != "empty"
            and row.get("principal_id") not in owners
            and row in _permission_rows(silver, workspace_id, row.get("item_id"), assessment)
            for row in silver.permissions
        )
        eligible += 1
        if non_owner_access or non_owner_item:
            shared_count += 1
            contribs.append(_contrib(config, assessment, kpi, workspace_id, "workspace", "numerator", "non_owner_share"))
        else:
            contribs.append(_contrib(config, assessment, kpi, workspace_id, "workspace", "denominator", "owner_only"))
    if not workspaces:
        return _pack(config, assessment, kpi, "ratio", "not_applicable", None, 0, 0, 0, 0, 0, 1.0, "No personal workspaces.", False, contribs, "personal inventory")
    coverage = _ratio(eligible, eligible + unknown) or 0.0
    if unknown:
        return _pack(config, assessment, kpi, "ratio", "insufficient", _ratio(shared_count, eligible), shared_count, eligible, eligible, excluded, unknown, coverage, "A personal workspace with missing permission evidence is not treated as unshared.", False, contribs, "permission coverage")
    return _pack(config, assessment, kpi, "ratio", "available", _ratio(shared_count, eligible), shared_count, eligible, eligible, excluded, unknown, coverage, "Personal workspaces with non-owner access or item permission.", True, contribs, "workspace and item sharing")


def noncompliant_workspace(silver, config, assessment, snap):
    kpi = "non_compliant_workspace_rate"
    required = silver.policy.get("required_workspace_tag")
    fabric = {row["workspace_id"]: row for row in silver.fabric if row.get("snapshot_date") == snap}
    users = {row["user_id"]: row for row in silver.users if row.get("snapshot_date") == snap}
    contribs = []
    bad = eligible = excluded = unknown = 0
    for workspace in _shared_workspaces(silver, snap):
        workspace_id = workspace["workspace_id"]
        if _exception(silver, workspace_id, "structural_compliance", assessment):
            excluded += 1
            contribs.append(_contrib(config, assessment, kpi, workspace_id, "workspace", "excluded", "structural_exception"))
            continue
        if not _access_present(silver, snap, workspace_id) or workspace_id not in fabric:
            unknown += 1
            contribs.append(_contrib(config, assessment, kpi, workspace_id, "workspace", "unknown", "missing_structure_evidence"))
            continue
        admins = [
            row for row in silver.access
            if row.get("snapshot_date") == snap and row.get("workspace_id") == workspace_id and row.get("evidence") == "workspace_access" and row.get("access_right") == "Admin"
        ]
        valid_admin = False
        for admin in admins:
            user = users.get(admin.get("principal_id"))
            if admin.get("principal_type") == "User" and user and user.get("account_enabled"):
                valid_admin = True
        tags = fabric[workspace_id].get("tags") or ""
        missing_admin = not valid_admin
        missing_tag = required not in tags.split(",")
        eligible += 1
        if missing_admin or missing_tag:
            bad += 1
            reason = "missing_admin_and_tag" if missing_admin and missing_tag else ("missing_admin" if missing_admin else "missing_tag")
            contribs.append(_contrib(config, assessment, kpi, workspace_id, "workspace", "numerator", reason))
        else:
            contribs.append(_contrib(config, assessment, kpi, workspace_id, "workspace", "denominator", "structurally_compliant"))
    coverage = _ratio(eligible, eligible + unknown) or 0.0
    if unknown:
        return _pack(config, assessment, kpi, "ratio", "insufficient", _ratio(bad, eligible), bad, eligible, eligible, excluded, unknown, coverage, "Structural compliance needs both access and workspace tag evidence.", False, contribs, "structure coverage")
    return _pack(config, assessment, kpi, "ratio", "available", _ratio(bad, eligible), bad, eligible, eligible, excluded, unknown, coverage, "Shared workspaces missing a valid administrator or the required tag.", True, contribs, "counted once")


def elevated_access(silver, config, assessment, snap):
    kpi = "elevated_access_sprawl"
    approved = {
        (row.get("workspace_id"), row.get("principal_id"))
        for row in silver.external_admins
        if _approved_external(silver, row.get("workspace_id"), row.get("principal_id"), assessment)
    }
    contribs = []
    sprawl = eligible = unknown = 0
    for workspace in _shared_workspaces(silver, snap):
        workspace_id = workspace["workspace_id"]
        if not _access_present(silver, snap, workspace_id):
            unknown += 1
            contribs.append(_contrib(config, assessment, kpi, workspace_id, "workspace", "unknown", "missing_access_extract"))
            continue
        admins = [
            row for row in silver.access
            if row.get("snapshot_date") == snap and row.get("workspace_id") == workspace_id and row.get("evidence") == "workspace_access" and row.get("access_right") == "Admin"
        ]
        extra = []
        for admin in admins:
            principal = admin.get("principal_id")
            if (workspace_id, principal) in approved:
                continue
            # The workspace baseline admin is the earliest configured internal admin already present.
            # An admin is unnecessary when the principal is a guest who is not on the approved external list,
            # or when more than the approved set holds Admin. Internal admins observed as the workspace admin
            # are the baseline. Guests and any additional unapproved admin count.
            extra.append(admin)
        baseline = [row for row in extra if row.get("principal_type") == "User"]
        # Baseline: keep the first internal member admin as approved operational admin.
        member_admins = []
        users = {row["user_id"]: row for row in silver.users if row.get("snapshot_date") == snap}
        unnecessary = 0
        for admin in admins:
            user = users.get(admin.get("principal_id"))
            if (workspace_id, admin.get("principal_id")) in approved:
                continue
            if user and user.get("user_type") == "Guest":
                unnecessary += 1
                contribs.append(_contrib(config, assessment, kpi, admin.get("principal_id"), "principal", "numerator", "unapproved_guest_admin"))
            elif user and user.get("user_type") == "Member":
                member_admins.append(admin)
        if len(member_admins) > 1:
            unnecessary += len(member_admins) - 1
        eligible += 1
        if unnecessary:
            sprawl += 1
            contribs.append(_contrib(config, assessment, kpi, workspace_id, "workspace", "numerator", "unnecessary_admin"))
        else:
            contribs.append(_contrib(config, assessment, kpi, workspace_id, "workspace", "denominator", "approved_admins_only"))
    coverage = _ratio(eligible, eligible + unknown) or 0.0
    if unknown and (_ratio(unknown, eligible + unknown) or 0) > config["access_missing_limit"]:
        return _pack(config, assessment, kpi, "ratio", "unavailable", None, sprawl, eligible, eligible, 0, unknown, coverage, "Access evidence is too incomplete to assess elevated access.", False, contribs, "access coverage")
    return _pack(config, assessment, kpi, "ratio", "available", _ratio(sprawl, eligible), sprawl, eligible, eligible, 0, unknown, coverage, "Shared workspaces with an administrator outside the approved baseline.", unknown == 0, contribs, "approved external admins excluded")


def _month_refreshes(silver, assessment):
    start = _month_start(assessment)
    rows = []
    for row in silver.refreshes:
        started = _date(row.get("start_time"))
        if started and start <= started <= assessment:
            rows.append(row)
    return rows


def _truncated_models(silver, assessment) -> set[str]:
    """A month is incomplete only when reconstructed history still starts inside the month
    after a truncated source extract. Earlier snapshots can restore attempts the latest
    60-row response omitted.
    """
    truncated = set()
    start = _month_start(assessment)
    snap = silver.snapshot_date(assessment)
    for extract in silver.refresh_extracts:
        if extract.get("snapshot_date") != snap or extract.get("source_coverage") != "truncated":
            continue
        model_id = extract.get("model_id")
        month_attempts = [
            row for row in silver.refreshes
            if row.get("model_id") == model_id and _date(row.get("start_time")) and start <= _date(row.get("start_time")) <= assessment
        ]
        if not month_attempts:
            continue
        earliest = min(_date(row["start_time"]) for row in month_attempts)
        earlier_extract = any(
            row.get("model_id") == model_id and row.get("snapshot_date") and start.isoformat() <= row["snapshot_date"] < (snap or "")
            for row in silver.refresh_extracts
        )
        if earliest > start and not earlier_extract:
            truncated.add(model_id)
    return truncated


def refresh_failure(silver, config, assessment, snap):
    kpi = "refresh_failure_rate"
    truncated = _truncated_models(silver, assessment)
    contribs = []
    failed = terminal = excluded = 0
    models = set()
    for row in _month_refreshes(silver, assessment):
        models.add(row.get("model_id"))
        if row.get("model_id") in truncated:
            excluded += 1
            continue
        if row.get("status") not in {"Completed", "Failed"}:
            excluded += 1
            contribs.append(_contrib(config, assessment, kpi, row.get("request_id"), "refresh", "excluded", "non_terminal"))
            continue
        terminal += 1
        if row.get("status") == "Failed":
            failed += 1
            contribs.append(_contrib(config, assessment, kpi, row.get("request_id"), "refresh", "numerator", "failed"))
        else:
            contribs.append(_contrib(config, assessment, kpi, row.get("request_id"), "refresh", "denominator", "completed"))
    coverage = _ratio(len(models) - len(truncated), len(models)) if models else 1.0
    if terminal == 0:
        return _pack(config, assessment, kpi, "ratio", "not_applicable", None, failed, terminal, terminal, excluded, len(truncated), coverage or 0.0, "No terminal refresh attempts in the assessment month.", False, contribs, "refresh month")
    status = "available" if not truncated else "insufficient"
    return _pack(config, assessment, kpi, "ratio", status, _ratio(failed, terminal), failed, terminal, terminal, excluded, len(truncated), coverage or 0.0, "Failed terminal refreshes divided by completed and failed refreshes.", not truncated, contribs, "truncated models excluded")


def long_running(silver, config, assessment, snap):
    kpi = "long_running_refresh_rate"
    truncated = _truncated_models(silver, assessment)
    contribs = []
    long_count = eligible = excluded = unknown = 0
    for row in _month_refreshes(silver, assessment):
        if row.get("model_id") in truncated or row.get("status") != "Completed":
            excluded += 1
            continue
        if not row.get("start_time") or not row.get("end_time"):
            unknown += 1
            contribs.append(_contrib(config, assessment, kpi, row.get("request_id"), "refresh", "unknown", "missing_timestamp"))
            continue
        requirement = silver.freshness.get(row.get("model_id")) or {}
        threshold = float(requirement.get("duration_threshold_minutes") or 0)
        duration = (_dt(row["end_time"]) - _dt(row["start_time"])).total_seconds() / 60
        eligible += 1
        if duration > threshold:
            long_count += 1
            contribs.append(_contrib(config, assessment, kpi, row.get("request_id"), "refresh", "numerator", "long_running"))
        else:
            contribs.append(_contrib(config, assessment, kpi, row.get("request_id"), "refresh", "denominator", "within_duration"))
    if eligible == 0 and unknown == 0:
        return _pack(config, assessment, kpi, "ratio", "not_applicable", None, 0, 0, 0, excluded, unknown, 1.0, "No completed refreshes with timestamps.", False, contribs, "duration")
    coverage = _ratio(eligible, eligible + unknown) or 0.0
    status = "insufficient" if unknown or truncated else "available"
    return _pack(config, assessment, kpi, "ratio", status, _ratio(long_count, eligible), long_count, eligible, eligible, excluded, unknown, coverage, "Completed refreshes over the model duration threshold.", status == "available", contribs, "failed refreshes excluded")


def model_reuse(silver, config, assessment, snap):
    kpi = "model_reuse_rate"
    exception_workspaces = {row["workspace_id"] for row in silver.exceptions if _exception(silver, row.get("workspace_id"), "single_report_model", assessment)}
    contribs = []
    reused = eligible = excluded = 0
    models = [row for row in silver.models if row.get("snapshot_date") == snap]
    reports = [row for row in silver.reports if row.get("snapshot_date") == snap]
    for model in models:
        bound = {row["report_id"] for row in reports if row.get("dataset_id") == model["model_id"]}
        if model.get("workspace_id") in exception_workspaces or len(bound) == 0:
            excluded += 1
            reason = "single_report_exception" if model.get("workspace_id") in exception_workspaces else "no_report_binding"
            contribs.append(_contrib(config, assessment, kpi, model["model_id"], "semantic_model", "excluded", reason))
            continue
        eligible += 1
        if len(bound) >= 2:
            reused += 1
            contribs.append(_contrib(config, assessment, kpi, model["model_id"], "semantic_model", "numerator", "multiple_bindings"))
        else:
            contribs.append(_contrib(config, assessment, kpi, model["model_id"], "semantic_model", "denominator", "single_binding"))
    if eligible == 0:
        return _pack(config, assessment, kpi, "ratio", "not_applicable", None, reused, eligible, eligible, excluded, 0, 1.0, "No reuse-eligible models.", False, contribs, "bindings")
    return _pack(config, assessment, kpi, "ratio", "available", _ratio(reused, eligible), reused, eligible, eligible, excluded, 0, 1.0, "Models bound to at least two reports divided by models with at least one binding.", True, contribs, "historical snapshot bindings")


def gateway_dependency(silver, config, assessment, snap):
    kpi = "gateway_dependency_rate"
    contribs = []
    dependent = eligible = excluded = unknown = 0
    for model in [row for row in silver.models if row.get("snapshot_date") == snap]:
        architecture = silver.architecture.get(model["model_id"])
        if architecture != "cloud_preferred":
            excluded += 1
            contribs.append(_contrib(config, assessment, kpi, model["model_id"], "semantic_model", "excluded", architecture or "missing_architecture"))
            continue
        # The Kinfield scan writes gatewayId only when a gateway is bound. An omitted
        # key on a cloud-preferred model is observed absence, not missing evidence.
        if model.get("gateway_id"):
            pass
        eligible += 1
        if model.get("gateway_id"):
            dependent += 1
            contribs.append(_contrib(config, assessment, kpi, model["model_id"], "semantic_model", "numerator", "cloud_preferred_with_gateway"))
        else:
            contribs.append(_contrib(config, assessment, kpi, model["model_id"], "semantic_model", "denominator", "cloud_preferred_without_gateway"))
    coverage = _ratio(eligible, eligible + unknown) or 0.0
    if unknown:
        return _pack(config, assessment, kpi, "ratio", "insufficient", _ratio(dependent, eligible), dependent, eligible, eligible, excluded, unknown, coverage, "Missing datasource evidence is not treated as gateway-free.", False, contribs, "datasource coverage")
    if eligible == 0:
        return _pack(config, assessment, kpi, "ratio", "not_applicable", None, 0, 0, 0, excluded, 0, 1.0, "No cloud-preferred models.", False, contribs, "architecture")
    return _pack(config, assessment, kpi, "ratio", "available", _ratio(dependent, eligible), dependent, eligible, eligible, excluded, unknown, coverage, "Cloud-preferred models with a gateway divided by cloud-preferred models.", True, contribs, "gateway id")


def incident_frequency(silver, config, assessment, snap):
    kpi = "incident_frequency"
    start = _month_start(assessment)
    contribs = []
    count = 0
    for row in silver.incidents:
        opened = _date(row.get("opened_time"))
        if not opened or not (start <= opened <= assessment):
            continue
        if row.get("duplicate_of"):
            contribs.append(_contrib(config, assessment, kpi, row.get("incident_id"), "incident", "excluded", "duplicate"))
            continue
        if int(row.get("severity") or 0) not in config["qualifying_incident_severities"] or row.get("category") not in config["qualifying_incident_categories"]:
            contribs.append(_contrib(config, assessment, kpi, row.get("incident_id"), "incident", "excluded", "nonqualifying"))
            continue
        count += 1
        contribs.append(_contrib(config, assessment, kpi, row.get("incident_id"), "incident", "numerator", "qualifying_incident"))
    return _pack(config, assessment, kpi, "count", "available", float(count), count, None, count, 0, 0, 1.0, "Qualifying incidents opened in the assessment month through the assessment date.", True, contribs, "raw count; December proration is a scoring rule")


def gateway_availability(silver, config, assessment, snap):
    kpi = "gateway_availability"
    start = datetime.fromisoformat(_month_start(assessment).isoformat() + "T00:00:00+00:00")
    end = datetime.fromisoformat(assessment.isoformat() + "T23:59:59+00:00")
    expected_minutes = int((end - start).total_seconds() // 60) + 1
    gateways = sorted({row["gateway_id"] for row in silver.gateway_intervals})
    available = observed = unknown = maintenance = missing = 0
    contribs = []
    for gateway_id in gateways:
        rows = [row for row in silver.gateway_intervals if row.get("gateway_id") == gateway_id]
        covered = 0
        for row in rows:
            interval_start = _dt(row.get("interval_start"))
            interval_end = _dt(row.get("interval_end"))
            if not interval_start or not interval_end or interval_end <= start or interval_start > end:
                continue
            minutes = int((min(interval_end, end) - max(interval_start, start)).total_seconds() // 60)
            covered += minutes
            state = row.get("state")
            if state == "maintenance":
                maintenance += minutes
            elif state == "available":
                available += minutes
                observed += minutes
            elif state == "unavailable":
                observed += minutes
                contribs.append(_contrib(config, assessment, kpi, gateway_id, "gateway", "numerator", "unavailable_interval"))
            else:
                unknown += minutes
        net_expected = expected_minutes - 0
        gap = max(expected_minutes - covered, 0)
        missing += gap
    net = expected_minutes * len(gateways) - maintenance
    unknown_or_missing = unknown + missing
    coverage = _ratio(observed, net) if net else 0.0
    if net and unknown_or_missing / net > config["gateway_unknown_limit"]:
        return _pack(config, assessment, kpi, "ratio", "insufficient", None, available, observed, observed, maintenance, unknown_or_missing, coverage or 0.0, "Unknown or missing gateway minutes exceed 5 percent of net expected time.", False, contribs, "gateway coverage")
    if observed == 0:
        return _pack(config, assessment, kpi, "ratio", "unavailable", None, 0, 0, 0, maintenance, unknown_or_missing, 0.0, "No observed gateway minutes.", False, contribs, "gateway coverage")
    return _pack(config, assessment, kpi, "ratio", "available", available / observed, available, observed, observed, maintenance, unknown_or_missing, coverage or 0.0, "Available minutes divided by observed minutes after maintenance is removed.", True, contribs, "duration weighted")


def _capacity_window(silver, assessment):
    start = _month_start(assessment).isoformat()
    end = assessment.isoformat()
    return [row for row in silver.capacity_hours if start <= str(row.get("hour_start"))[:10] <= end]


def capacity_throttling(silver, config, assessment, snap):
    kpi = "capacity_throttling_rate"
    rows = _capacity_window(silver, assessment)
    observed = [row for row in rows if row.get("telemetry_observed")]
    eligible_ops = sum(int(row.get("eligible_operations") or 0) for row in observed)
    throttled = sum(int(row.get("delayed_operations") or 0) + int(row.get("rejected_operations") or 0) for row in observed)
    contribs = [
        _contrib(config, assessment, kpi, f"{row.get('capacity_id')}|{row.get('hour_start')}", "capacity_hour", "numerator", "throttled_operations")
        for row in observed
        if int(row.get("delayed_operations") or 0) + int(row.get("rejected_operations") or 0) > 0
    ]
    provisioned_hours = len(rows)
    coverage = _ratio(len(observed), provisioned_hours) if provisioned_hours else 0.0
    if not rows or (coverage or 0) < config["capacity_observed_floor"]:
        return _pack(config, assessment, kpi, "ratio", "insufficient", None, throttled, eligible_ops, eligible_ops, 0, provisioned_hours - len(observed), coverage or 0.0, "Observed capacity hours are below 90 percent of recorded hours.", False, contribs, "capacity coverage")
    if eligible_ops == 0:
        return _pack(config, assessment, kpi, "ratio", "not_applicable", None, 0, 0, 0, 0, 0, coverage or 0.0, "No eligible operations.", False, contribs, "operations")
    return _pack(config, assessment, kpi, "ratio", "available", throttled / eligible_ops, throttled, eligible_ops, eligible_ops, 0, 0, coverage or 0.0, "Delayed and rejected operations divided by eligible operations.", True, contribs, "interactive and background included")


def active_users(silver, config, assessment, snap):
    kpi = "active_monthly_users"
    start = _month_start(assessment)
    complete = _activity_complete(silver, start, assessment, config)
    views = _views(silver, start, assessment, config)
    users = {row.get("user_id") for row in views if row.get("user_id")}
    blank = sum(1 for row in views if not row.get("user_id"))
    target = silver.adoption.get("full_month_active_users")
    if assessment.month == 12:
        target = None if target is None else target * config["observed_days_december"] / config["full_month_days_december"]
    contribs = [_contrib(config, assessment, kpi, user_id, "user", "numerator", "viewed_report") for user_id in sorted(users)]
    if not complete:
        return _pack(config, assessment, kpi, "users", "insufficient", None, len(users), None, len(users), 0, blank, 0.0, "Activity evidence is incomplete for the assessment month.", False, contribs, f"target={target}")
    return _pack(config, assessment, kpi, "users", "available", float(len(users)), len(users), None, len(users), 0, blank, 1.0, "Distinct users with a report view in the assessment month.", True, contribs, f"target={target}")


def endorsed_consumption(silver, config, assessment, snap):
    kpi = "endorsed_content_consumption"
    start = _month_start(assessment)
    if not _activity_complete(silver, start, assessment, config):
        return _pack(config, assessment, kpi, "ratio", "insufficient", None, None, None, 0, 0, 0, 0.0, "Activity evidence is incomplete for the assessment month.", False, [], "activity coverage")
    views = _views(silver, start, assessment, config)
    contribs = []
    endorsed = eligible = unknown = 0
    for event in views:
        event_day = _date(event.get("creation_time"))
        history = [
            row for row in silver.reports
            if row.get("report_id") == event.get("report_id") and row.get("snapshot_date") and event_day and row["snapshot_date"] <= event_day.isoformat()
        ]
        if not history:
            unknown += 1
            contribs.append(_contrib(config, assessment, kpi, event.get("event_id"), "activity", "unknown", "missing_endorsement_history"))
            continue
        latest = sorted(history, key=lambda row: row["snapshot_date"])[-1]
        value = latest.get("endorsement")
        if value not in (None, "") and value not in config["endorsed_values"]:
            unknown += 1
            contribs.append(_contrib(config, assessment, kpi, event.get("event_id"), "activity", "unknown", "unknown_endorsement"))
            continue
        eligible += 1
        if value in config["endorsed_values"]:
            endorsed += 1
            contribs.append(_contrib(config, assessment, kpi, event.get("event_id"), "activity", "numerator", "endorsed_view"))
        else:
            contribs.append(_contrib(config, assessment, kpi, event.get("event_id"), "activity", "denominator", "unendorsed_view"))
    if unknown:
        return _pack(config, assessment, kpi, "ratio", "insufficient", _ratio(endorsed, eligible), endorsed, eligible, eligible, 0, unknown, _ratio(eligible, eligible + unknown) or 0.0, "Views without endorsement history are not treated as unendorsed.", False, contribs, "endorsement history")
    if eligible == 0:
        return _pack(config, assessment, kpi, "ratio", "not_applicable", None, 0, 0, 0, 0, 0, 1.0, "No report views joined to a snapshot.", False, contribs, "views")
    return _pack(config, assessment, kpi, "ratio", "available", endorsed / eligible, endorsed, eligible, eligible, 0, 0, 1.0, "Endorsed views divided by views with endorsement history.", True, contribs, "endorsement at view time")


def consumption_ratio(silver, config, assessment, snap):
    kpi = "consumption_to_creation_ratio"
    start = _month_start(assessment)
    if not _activity_complete(silver, start, assessment, config):
        return _pack(config, assessment, kpi, "views_per_create", "insufficient", None, None, None, 0, 0, 0, 0.0, "Activity evidence is incomplete.", False, [], "activity coverage")
    views = len(_views(silver, start, assessment, config))
    creates = sum(1 for row in silver.activity if row.get("operation") == "CreateReport" and _date(row.get("creation_time")) and start <= _date(row.get("creation_time")) <= assessment and _event_available(silver, row, config))
    target = config["minimum_consumption_target"]
    if assessment.month == 12:
        target = target * config["observed_days_december"] / config["full_month_days_december"]
    contribs = [
        _contrib(config, assessment, kpi, "consumption", "measure", "numerator", f"views={views}"),
        _contrib(config, assessment, kpi, "creation", "measure", "denominator", f"creates={creates}"),
    ]
    if views == 0 and creates == 0:
        return _pack(config, assessment, kpi, "views_per_create", "not_applicable", None, views, creates, 0, 0, 0, 1.0, "No consumption and no creation.", False, contribs, "not applicable")
    if creates == 0:
        return _pack(config, assessment, kpi, "views_per_create", "available", None, views, creates, views, 0, 0, 1.0, "No creation. The ratio is undefined.", True, contribs, f"minimum_consumption_target={target}")
    return _pack(config, assessment, kpi, "views_per_create", "available", views / creates, views, creates, views, 0, 0, 1.0, "Report views divided by report creations.", True, contribs, "higher consumption per create is not penalized")


def concentration(silver, config, assessment, snap):
    kpi = "concentration_of_attention"
    start = _month_start(assessment)
    if not _activity_complete(silver, start, assessment, config):
        return _pack(config, assessment, kpi, "ratio", "insufficient", None, None, None, 0, 0, 0, 0.0, "Activity evidence is incomplete.", False, [], "activity coverage")
    shared = {row["workspace_id"] for row in _shared_workspaces(silver, snap)}
    report_workspaces = {row["workspace_id"] for row in silver.reports if row.get("snapshot_date") == snap and row.get("workspace_id") in shared}
    eligible = sorted(report_workspaces)
    views = _views(silver, start, assessment, config)
    counts = {workspace_id: 0 for workspace_id in eligible}
    for event in views:
        if event.get("workspace_id") in counts:
            counts[event["workspace_id"]] += 1
    total = sum(counts.values())
    if total == 0:
        return _pack(config, assessment, kpi, "ratio", "not_applicable", None, 0, 0, len(eligible), 0, 0, 1.0, "No views in eligible workspaces.", False, [], "concentration")
    ranked = sorted(eligible, key=lambda workspace_id: (-counts[workspace_id], workspace_id))
    k = max(1, _half_away(config["concentration_fraction"] * len(eligible)))
    cutoff = counts[ranked[k - 1]]
    top = [workspace_id for workspace_id in ranked if counts[workspace_id] >= cutoff and counts[workspace_id] > 0 or (cutoff == 0 and workspace_id in ranked[:k])]
    # Ties at the cutoff are included. Zero-view workspaces rank last and enter only when the cutoff itself is zero.
    top = []
    for workspace_id in ranked:
        if len(top) < k or counts[workspace_id] == cutoff:
            if counts[workspace_id] == cutoff or len(top) < k:
                top.append(workspace_id)
        if len(top) >= k and counts[workspace_id] < cutoff:
            break
    # The loop above can stop before a later tie if sort is stable by id. Rebuild explicitly.
    top = [workspace_id for workspace_id in ranked if counts[workspace_id] > cutoff or counts[workspace_id] == cutoff]
    if cutoff == 0:
        top = ranked[:k]
    top_views = sum(counts[workspace_id] for workspace_id in top)
    contribs = [
        _contrib(config, assessment, kpi, workspace_id, "workspace", "numerator" if workspace_id in top else "denominator", f"views={counts[workspace_id]}")
        for workspace_id in ranked
    ]
    return _pack(config, assessment, kpi, "ratio", "available", top_views / total, top_views, total, len(eligible), 0, 0, 1.0, "Views in the top workspace set, including cutoff ties, divided by eligible workspace views.", True, contribs, f"cutoff_count={k}")


def cost_per_user(silver, config, assessment, snap):
    kpi = "cost_per_active_user"
    users_result, _, _ = active_users(silver, config, assessment, snap)
    start = _month_start(assessment).isoformat()
    end = assessment.isoformat()
    license_rows = [row for row in silver.license_spend if row.get("period_start") == start and row.get("period_end") == end]
    capacity_rows = [row for row in silver.capacity_spend if row.get("period_start") == start and row.get("period_end") == end]
    if not license_rows or not capacity_rows:
        return _pack(config, assessment, kpi, "demonstration_dollars_per_user", "unavailable", None, None, None, 0, 0, 0, 0.0, "Expenditure evidence is missing for the assessment period.", False, [], "expenditure")
    spend = sum(float(row.get("amount_demonstration_dollars") or 0) for row in license_rows + capacity_rows)
    if users_result["evidence_status"] != "available":
        return _pack(config, assessment, kpi, "demonstration_dollars_per_user", "insufficient", None, spend, None, 0, 0, 0, 0.0, "Active-user evidence is incomplete.", False, [], "active users")
    users = users_result["actual_value"] or 0
    if users == 0 and spend > 0:
        return _pack(config, assessment, kpi, "demonstration_dollars_per_user", "unavailable", None, spend, 0, 0, 0, 0, 1.0, "Positive expenditure with zero active users.", False, [], "zero denominator")
    contribs = [_contrib(config, assessment, kpi, "expenditure", "measure", "numerator", f"demonstration_dollars={spend}")]
    return _pack(config, assessment, kpi, "demonstration_dollars_per_user", "available", spend / users, spend, users, users, 0, 0, 1.0, "Demonstration expenditure divided by active monthly users.", True, contribs, "not a Microsoft price")


def unused_capacity_cost(silver, config, assessment, snap):
    kpi = "unused_capacity_cost"
    start = _month_start(assessment).isoformat()
    end = assessment.isoformat()
    spend_rows = [row for row in silver.capacity_spend if row.get("period_start") == start and row.get("period_end") == end]
    hours = _capacity_window(silver, assessment)
    if not spend_rows:
        return _pack(config, assessment, kpi, "ratio", "unavailable", None, None, None, 0, 0, 0, 0.0, "Capacity expenditure is missing.", False, [], "expenditure")
    provisioned = sum(int(row.get("provisioned_minutes") or 0) for row in hours)
    observed_rows = [row for row in hours if row.get("telemetry_observed")]
    observed_time = sum(int(row.get("provisioned_minutes") or 0) for row in observed_rows)
    unobserved = provisioned - observed_time
    # observed_minutes in the source is utilized time, not telemetry coverage.
    coverage = _ratio(observed_time, provisioned) if provisioned else 0.0
    if provisioned and (1 - (coverage or 0)) > config["capacity_unobserved_limit"]:
        return _pack(config, assessment, kpi, "ratio", "insufficient", None, None, None, 0, 0, unobserved, coverage or 0.0, "Unobserved capacity time exceeds 10 percent of provisioned time.", False, [], "telemetry coverage")
    estimate = 0.0
    expenditure = 0.0
    contribs = []
    for spend in spend_rows:
        capacity_id = spend["capacity_id"]
        amount = float(spend.get("amount_demonstration_dollars") or 0)
        cap_hours = [row for row in hours if row.get("capacity_id") == capacity_id]
        cap_provisioned = sum(int(row.get("provisioned_minutes") or 0) for row in cap_hours)
        idle = 0
        for row in cap_hours:
            if row.get("telemetry_observed") and float(row.get("utilization_pct") or 0) < config["idle_utilization_below"]:
                idle += int(row.get("provisioned_minutes") or 0)
        headroom = config["headroom_fraction"] * cap_provisioned
        chargeable = max(idle - headroom, 0)
        part = 0.0 if cap_provisioned == 0 else amount * chargeable / cap_provisioned
        estimate += part
        expenditure += amount
        contribs.append(_contrib(config, assessment, kpi, capacity_id, "capacity", "numerator", f"estimated_unused={part:.4f}"))
    actual = None if expenditure == 0 else estimate / expenditure
    return _pack(config, assessment, kpi, "ratio", "available", actual, estimate, expenditure, expenditure, 0, 0, coverage or 0.0, "Estimated unused capacity cost divided by recorded capacity expenditure.", True, contribs, "estimate is not recoverable savings")


def utilization_efficiency(silver, config, assessment, snap):
    kpi = "capacity_utilization_efficiency"
    hours = _capacity_window(silver, assessment)
    provisioned = sum(int(row.get("provisioned_minutes") or 0) for row in hours)
    observed = [row for row in hours if row.get("telemetry_observed")]
    observed_minutes = sum(int(row.get("provisioned_minutes") or 0) for row in observed)
    healthy = sum(
        int(row.get("provisioned_minutes") or 0)
        for row in observed
        if config["healthy_utilization_min"] <= float(row.get("utilization_pct") or 0) <= config["healthy_utilization_max"]
    )
    coverage = _ratio(observed_minutes, provisioned) if provisioned else 0.0
    if not provisioned or (coverage or 0) < config["capacity_observed_floor"]:
        return _pack(config, assessment, kpi, "ratio", "insufficient", None, healthy, observed_minutes, observed_minutes, 0, provisioned - observed_minutes, coverage or 0.0, "Observed capacity minutes are below 90 percent of provisioned minutes.", False, [], "telemetry coverage")
    if observed_minutes == 0:
        return _pack(config, assessment, kpi, "ratio", "not_applicable", None, 0, 0, 0, 0, 0, coverage or 0.0, "No observed minutes.", False, [], "utilization")
    return _pack(config, assessment, kpi, "ratio", "available", healthy / observed_minutes, healthy, observed_minutes, observed_minutes, 0, 0, coverage or 0.0, "Healthy observed minutes divided by observed minutes.", True, [], "40 through 80 inclusive")


def workload_alignment(silver, config, assessment, snap):
    kpi = "workload_to_license_alignment"
    shared = _shared_workspaces(silver, snap)
    requirements = {row["workspace_id"]: row for row in silver.workloads}
    capacities = {row["capacity_id"]: row for row in silver.capacities if row.get("snapshot_date") == snap}
    licenses = {}
    extracted_users = set()
    for row in silver.licenses:
        if row.get("snapshot_date") == snap:
            extracted_users.add(row.get("user_id"))
            if row.get("sku_part_number") == "POWER_BI_PRO":
                licenses[row.get("user_id")] = True
    contribs = []
    aligned = eligible = excluded = unknown = unclassified = 0
    for workspace in shared:
        workspace_id = workspace["workspace_id"]
        requirement = requirements.get(workspace_id)
        if requirement is None:
            unclassified += 1
            contribs.append(_contrib(config, assessment, kpi, workspace_id, "workspace", "excluded", "unclassified"))
            continue
        if _exception(silver, workspace_id, "workload_placement", assessment):
            excluded += 1
            contribs.append(_contrib(config, assessment, kpi, workspace_id, "workspace", "excluded", "approved_exception"))
            continue
        if not _access_present(silver, snap, workspace_id):
            unknown += 1
            contribs.append(_contrib(config, assessment, kpi, workspace_id, "workspace", "unknown", "missing_access_extract"))
            continue
        placement_ok = _placement_ok(requirement.get("capacity_placement"), workspace.get("capacity_id"), capacities)
        license_ok = True
        license_unknown = False
        if requirement.get("license_requirement") == "named_user_power_bi":
            principals = [
                row.get("principal_id")
                for row in silver.access
                if row.get("snapshot_date") == snap and row.get("workspace_id") == workspace_id and row.get("evidence") == "workspace_access" and row.get("principal_type") == "User"
            ]
            for principal in principals:
                if principal not in extracted_users:
                    license_unknown = True
                elif not licenses.get(principal):
                    license_ok = False
        if license_unknown:
            unknown += 1
            contribs.append(_contrib(config, assessment, kpi, workspace_id, "workspace", "unknown", "missing_license_evidence"))
            continue
        eligible += 1
        if placement_ok and license_ok:
            aligned += 1
            contribs.append(_contrib(config, assessment, kpi, workspace_id, "workspace", "numerator", "aligned"))
        else:
            reason = "license_and_placement" if not placement_ok and not license_ok else ("placement" if not placement_ok else "license")
            contribs.append(_contrib(config, assessment, kpi, workspace_id, "workspace", "denominator", reason))
    if shared and unclassified / len(shared) > config["unclassified_workspace_limit"]:
        return _pack(config, assessment, kpi, "ratio", "insufficient", None, aligned, eligible, eligible, excluded + unclassified, unknown, 0.0, "Unclassified shared workspaces exceed 10 percent.", False, contribs, "classification coverage")
    coverage = _ratio(eligible, eligible + unknown) or 0.0
    if unknown:
        return _pack(config, assessment, kpi, "ratio", "insufficient", _ratio(aligned, eligible), aligned, eligible, eligible, excluded + unclassified, unknown, coverage, "Missing license or access evidence is not treated as aligned.", False, contribs, "license coverage")
    if eligible == 0:
        return _pack(config, assessment, kpi, "ratio", "not_applicable", None, 0, 0, 0, excluded + unclassified, 0, 1.0, "No eligible classified workspaces.", False, contribs, "workload")
    return _pack(config, assessment, kpi, "ratio", "available", aligned / eligible, aligned, eligible, eligible, excluded + unclassified, unknown, coverage, "Workspaces meeting both the license requirement and the capacity placement requirement.", True, contribs, "placement alone is not licensing compliance")


def _placement_ok(requirement, capacity_id, capacities) -> bool:
    capacity = capacities.get(capacity_id) if capacity_id else None
    active = bool(capacity and capacity.get("state") == "Active")
    if requirement == "shared_only":
        return not capacity_id
    if requirement == "dedicated":
        return active
    if requirement == "shared_or_dedicated":
        return (not capacity_id) or active
    return False
