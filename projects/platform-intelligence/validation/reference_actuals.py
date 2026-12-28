"""Independent KPI recomputation from Silver tables.

This module does not import platform_intelligence.gold.kpis.
"""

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


def _day(value) -> str:
    return str(value)[:10]


def _ratio(numerator, denominator):
    if not denominator:
        return None
    return numerator / denominator


def recompute(silver_dir: Path, config: dict) -> dict:
    data = {
        "activity": _rows(silver_dir / "activity_event.parquet"),
        "coverage": {row["activity_date"]: row for row in _rows(silver_dir / "activity_coverage_day.parquet")},
        "lifecycle": _rows(silver_dir / "content_lifecycle.parquet"),
        "incidents": _rows(silver_dir / "incident.parquet"),
        "refreshes": _rows(silver_dir / "refresh_attempt.parquet"),
        "hours": _rows(silver_dir / "capacity_hour.parquet"),
        "reports": _rows(silver_dir / "report_snapshot.parquet"),
        "models": _rows(silver_dir / "model_snapshot.parquet"),
        "workspaces": _rows(silver_dir / "workspace_snapshot.parquet"),
        "fabric": _rows(silver_dir / "fabric_workspace_snapshot.parquet"),
        "access": _rows(silver_dir / "access_assignment.parquet"),
        "access_extracts": _rows(silver_dir / "access_extract.parquet"),
        "ownership": _rows(silver_dir / "ownership.parquet"),
        "freshness": {row["model_id"]: row for row in _rows(silver_dir / "freshness_requirement.parquet")},
        "architecture": {row["model_id"]: row["architecture_class"] for row in _rows(silver_dir / "gateway_architecture.parquet")},
        "exceptions": _rows(silver_dir / "governance_exception.parquet"),
        "external": _rows(silver_dir / "approved_external_admin.parquet"),
        "users": _rows(silver_dir / "user_snapshot.parquet"),
        "licenses": _rows(silver_dir / "license_detail.parquet"),
        "workloads": _rows(silver_dir / "workload_requirement.parquet"),
        "capacities": _rows(silver_dir / "capacity_snapshot.parquet"),
        "intervals": _rows(silver_dir / "gateway_interval.parquet"),
        "license_spend": _rows(silver_dir / "license_expenditure.parquet"),
        "capacity_spend": _rows(silver_dir / "capacity_expenditure.parquet"),
        "permissions": _rows(silver_dir / "item_permission.parquet"),
        "policy": json.loads((silver_dir / "documents.json").read_text(encoding="utf-8")).get("supplementary.governance_policy", {}),
    }
    results = {}
    runs = config.get("assessment_runs") or [
        {"assessment_date": day, "assessment_version": config["assessment_version"], "evidence_cutoff": config["publication_time"]}
        for day in config["assessment_dates"]
    ]
    for run in runs:
        key = run["assessment_date"] if run["assessment_version"] == config["assessment_version"] else f"{run['assessment_date']}|{run['assessment_version']}"
        results[key] = _one(data, config, date.fromisoformat(run["assessment_date"]), run.get("evidence_cutoff") or config["publication_time"])
    return results


def _day_available(coverage, day: date, cutoff: str) -> bool:
    row = coverage.get(day.isoformat())
    if not row or not row.get("covered"):
        return False
    available = row.get("available_at")
    return not available or available <= cutoff


def _complete(coverage, start: date, end: date, cutoff: str) -> bool:
    cursor = start
    while cursor <= end:
        if not _day_available(coverage, cursor, cutoff):
            return False
        cursor += timedelta(days=1)
    return True


def _exception_on(exceptions, workspace_id, kind, day: date) -> bool:
    for row in exceptions:
        if row.get("workspace_id") != workspace_id or row.get("exception_type") != kind or row.get("approval_status") != "approved":
            continue
        start = _day(row.get("effective_from"))
        end = row.get("effective_to")
        if start <= day.isoformat() and (not end or day.isoformat() <= _day(end)):
            return True
    return False


def _lifecycle(data, content_id, day: date):
    rows = []
    for row in data["lifecycle"]:
        if row.get("content_id") != content_id:
            continue
        start = _day(row.get("effective_from"))
        end = row.get("effective_to")
        if start <= day.isoformat() and (not end or day.isoformat() <= _day(end)):
            rows.append(row)
    return sorted(rows, key=lambda row: row.get("effective_from") or "")[-1] if rows else None


def _snap(data, day: date) -> str:
    dates = sorted({row["snapshot_date"] for row in data["workspaces"] if row.get("snapshot_date") and row["snapshot_date"] <= day.isoformat()})
    return dates[-1]


def _shared(data, snap: str) -> set[str]:
    fabric = {row["workspace_id"]: row for row in data["fabric"] if row.get("snapshot_date") == snap}
    ids = set()
    for row in data["workspaces"]:
        if row.get("snapshot_date") != snap:
            continue
        meta = fabric.get(row["workspace_id"], row)
        if meta.get("workspace_type") == "Personal" or meta.get("state") == "Deleted" or row.get("workspace_type") == "Personal":
            continue
        ids.add(row["workspace_id"])
    return ids


def _one(data, config, day: date, cutoff: str) -> dict:
    day_text = day.isoformat()
    start = day.replace(day=1)
    snap = _snap(data, day)
    shared = _shared(data, snap)
    month_complete = _complete(data["coverage"], start, day, cutoff)
    window_start = day - timedelta(days=config["unused_observation_days"] - 1)
    unused_complete = _complete(data["coverage"], window_start, day, cutoff)
    views = [row for row in data["activity"] if row.get("operation") == "ViewReport" and start.isoformat() <= _day(row.get("creation_time")) <= day_text and _day_available(data["coverage"], date.fromisoformat(_day(row.get("creation_time"))), cutoff)]
    creates = [row for row in data["activity"] if row.get("operation") == "CreateReport" and start.isoformat() <= _day(row.get("creation_time")) <= day_text and _day_available(data["coverage"], date.fromisoformat(_day(row.get("creation_time"))), cutoff)]
    users = {row.get("user_id") for row in views if row.get("user_id")}
    qualifying = [
        row for row in data["incidents"]
        if not row.get("duplicate_of")
        and int(row.get("severity") or 0) in config["qualifying_incident_severities"]
        and row.get("category") in config["qualifying_incident_categories"]
        and start.isoformat() <= _day(row.get("opened_time")) <= day_text
    ]
    terminal = [row for row in data["refreshes"] if row.get("status") in {"Completed", "Failed"} and start.isoformat() <= _day(row.get("start_time")) <= day_text]
    failed = sum(1 for row in terminal if row.get("status") == "Failed")
    month_hours = [row for row in data["hours"] if start.isoformat() <= _day(row.get("hour_start")) <= day_text]
    observed = [row for row in month_hours if row.get("telemetry_observed")]
    provisioned = sum(int(row.get("provisioned_minutes") or 0) for row in month_hours)
    observed_time = sum(int(row.get("provisioned_minutes") or 0) for row in observed)
    healthy = sum(int(row.get("provisioned_minutes") or 0) for row in observed if config["healthy_utilization_min"] <= float(row.get("utilization_pct") or 0) <= config["healthy_utilization_max"])
    throttled = sum(int(row.get("delayed_operations") or 0) + int(row.get("rejected_operations") or 0) for row in observed)
    eligible_ops = sum(int(row.get("eligible_operations") or 0) for row in observed)
    out = {
        "active_monthly_users": _item("available" if month_complete else "insufficient", float(len(users)) if month_complete else None),
        "consumption_to_creation_ratio": _item(
            "insufficient" if not month_complete else ("not_applicable" if not views and not creates else "available"),
            None if (not month_complete or not creates) else len(views) / len(creates),
        ),
        "incident_frequency": _item("available", float(len(qualifying))),
        "refresh_failure_rate": _item("available" if terminal else "not_applicable", _ratio(failed, len(terminal))),
        "capacity_utilization_efficiency": _item(
            "available" if provisioned and observed_time / provisioned >= config["capacity_observed_floor"] else "insufficient",
            None if not observed_time or observed_time / provisioned < config["capacity_observed_floor"] else healthy / observed_time,
        ),
        "capacity_throttling_rate": _item(
            "available" if month_hours and len(observed) / len(month_hours) >= config["capacity_observed_floor"] else "insufficient",
            None if not eligible_ops else throttled / eligible_ops,
        ),
        "unused_content_rate": _unused(data, config, day, snap, shared, unused_complete, cutoff),
        "stale_content_rate": _stale(data, day, snap),
        "orphaned_content_rate": _orphan(data, day, snap, shared),
        "individual_access_policy_violation_rate": _access(data, day, snap, shared),
        "personal_workspace_sharing_rate": _personal(data, day, snap),
        "non_compliant_workspace_rate": _structure(data, day, snap, shared),
        "elevated_access_sprawl": _sprawl(data, day, snap, shared),
        "long_running_refresh_rate": _long(data, day),
        "model_reuse_rate": _reuse(data, day, snap),
        "gateway_dependency_rate": _gateway(data, snap),
        "gateway_availability": _availability(data, config, day),
        "endorsed_content_consumption": _endorsed(data, config, day, month_complete, views),
        "concentration_of_attention": _concentration(data, config, day, snap, shared, month_complete, views),
        "cost_per_active_user": _cost(data, day, month_complete, len(users)),
        "unused_capacity_cost": _unused_cost(data, config, day, month_hours),
        "workload_to_license_alignment": _workload(data, config, day, snap, shared),
    }
    return out


def _item(status, actual):
    return {"status": status, "actual": actual}


def _unused(data, config, day, snap, shared, complete, cutoff):
    if not complete:
        return _item("insufficient", None)
    window_start = day - timedelta(days=config["unused_observation_days"] - 1)
    views = [row for row in data["activity"] if row.get("operation") == "ViewReport" and window_start.isoformat() <= _day(row.get("creation_time")) <= day.isoformat() and _day_available(data["coverage"], date.fromisoformat(_day(row.get("creation_time"))), cutoff)]
    viewed = {row.get("report_id") for row in views}
    used_models = {row.get("dataset_id") for row in views if row.get("dataset_id")}
    reports = [row for row in data["reports"] if row.get("snapshot_date") == snap]
    for event in views:
        history = [row for row in data["reports"] if row.get("report_id") == event.get("report_id") and row.get("snapshot_date") <= _day(event.get("creation_time"))]
        if history:
            used_models.add(sorted(history, key=lambda row: row["snapshot_date"])[-1].get("dataset_id"))
    unused = eligible = unknown = 0
    for row in reports:
        if row.get("workspace_id") not in shared:
            continue
        life = _lifecycle(data, row.get("report_id"), day)
        if life is None or not life.get("created_at"):
            unknown += 1
            continue
        if life.get("deleted_at") and _day(life.get("deleted_at")) <= day.isoformat():
            continue
        age = (day - date.fromisoformat(_day(life.get("created_at")))).days
        if age < config["unused_observation_days"]:
            continue
        eligible += 1
        if row.get("report_id") not in viewed:
            unused += 1
    for row in data["models"]:
        if row.get("snapshot_date") != snap or row.get("workspace_id") not in shared:
            continue
        life = _lifecycle(data, row.get("model_id"), day)
        if life is None or not life.get("created_at"):
            unknown += 1
            continue
        if life.get("deleted_at") and _day(life.get("deleted_at")) <= day.isoformat():
            continue
        created = _day(life.get("created_at"))
        if (day - date.fromisoformat(created)).days < config["unused_observation_days"]:
            continue
        eligible += 1
        if row.get("model_id") not in used_models:
            unused += 1
    if unknown:
        return _item("insufficient", None)
    return _item("available" if eligible else "not_applicable", _ratio(unused, eligible))


def _stale(data, day, snap):
    as_of = datetime.fromisoformat(day.isoformat() + "T23:59:59")
    stale = eligible = unknown = 0
    for model in [row for row in data["models"] if row.get("snapshot_date") == snap]:
        requirement = data["freshness"].get(model["model_id"])
        if not requirement or not requirement.get("refresh_dependent"):
            continue
        extracts = [row for row in data.get("refresh_extracts", [])]
        successes = [row for row in data["refreshes"] if row.get("model_id") == model["model_id"] and row.get("status") == "Completed" and row.get("end_time") and datetime.fromisoformat(str(row["end_time"]).replace("Z", "")) <= as_of]
        if not successes:
            unknown += 1
            continue
        latest = max(successes, key=lambda row: row["end_time"])
        age = (as_of - datetime.fromisoformat(str(latest["end_time"]).replace("Z", ""))).total_seconds() / 3600
        eligible += 1
        if age > float(requirement["max_age_hours"]):
            stale += 1
    status = "insufficient" if unknown else ("available" if eligible else "not_applicable")
    return _item(status, _ratio(stale, eligible))


def _owners(data, item_id, day):
    rows = []
    for row in data["ownership"]:
        if row.get("item_id") != item_id:
            continue
        start = _day(row.get("effective_from"))
        end = row.get("effective_to")
        if start <= day.isoformat() and (not end or day.isoformat() <= _day(end)):
            rows.append(row)
    return rows


def _owner_valid(owner) -> bool:
    return owner.get("owner_status") == "active" and owner.get("owner_kind") in {"user", "service", "group"}


def _owner_invalid(owner) -> bool:
    return owner.get("owner_status") in {"departed", "disabled", "absent"} or owner.get("owner_kind") == "none"


def _orphan(data, day, snap, shared):
    items = [("report", row["report_id"]) for row in data["reports"] if row.get("snapshot_date") == snap and row.get("workspace_id") in shared]
    items += [("model", row["model_id"]) for row in data["models"] if row.get("snapshot_date") == snap and row.get("workspace_id") in shared]
    orphaned = eligible = unknown = 0
    for _, item_id in items:
        owners = _owners(data, item_id, day)
        if not owners:
            unknown += 1
            continue
        if any(_owner_valid(owner) for owner in owners):
            eligible += 1
            continue
        if any(not _owner_valid(owner) and not _owner_invalid(owner) for owner in owners):
            unknown += 1
            continue
        eligible += 1
        orphaned += 1
    return _item("insufficient" if unknown else "available", _ratio(orphaned, eligible))


def _has_access(data, snap, workspace_id) -> bool:
    return any(row.get("snapshot_date") == snap and row.get("workspace_id") == workspace_id for row in data["access_extracts"])


def _access(data, day, snap, shared):
    limit = int(data["policy"].get("max_direct_users") or 0)
    violating = eligible = unknown = 0
    for workspace_id in shared:
        if _exception_on(data["exceptions"], workspace_id, "direct_user_limit", day):
            continue
        if not _has_access(data, snap, workspace_id):
            unknown += 1
            continue
        direct = [row for row in data["access"] if row.get("snapshot_date") == snap and row.get("workspace_id") == workspace_id and row.get("evidence") == "workspace_access" and row.get("principal_type") == "User" and row.get("access_right") in {"Member", "Contributor", "Viewer"}]
        eligible += 1
        if len(direct) > limit:
            violating += 1
    return _item("unavailable" if unknown / max(len(shared), 1) > 0.10 else "available", _ratio(violating, eligible))


def _personal(data, day, snap):
    personal = []
    fabric = {row["workspace_id"]: row for row in data["fabric"] if row.get("snapshot_date") == snap}
    for row in data["workspaces"]:
        if row.get("snapshot_date") == snap and (fabric.get(row["workspace_id"], row).get("workspace_type") == "Personal" or row.get("workspace_type") == "Personal"):
            personal.append(row["workspace_id"])
    shared_count = eligible = unknown = 0
    reports = [row for row in data["reports"] if row.get("snapshot_date") == snap]
    for workspace_id in personal:
        if _exception_on(data["exceptions"], workspace_id, "personal_sharing", day):
            continue
        workspace_reports = [row for row in reports if row.get("workspace_id") == workspace_id]
        missing = False
        for report in workspace_reports:
            observed = [
                row for row in data["permissions"]
                if row.get("workspace_id") == workspace_id and row.get("item_id") == report.get("report_id")
                and _day(row.get("effective_from")) <= day.isoformat()
                and (not row.get("effective_to") or day.isoformat() <= _day(row.get("effective_to")))
            ]
            if not report.get("users_observed") and not observed:
                missing = True
        if not _has_access(data, snap, workspace_id) or missing:
            unknown += 1
            continue
        owners = {row.get("principal_id") for row in data["access"] if row.get("snapshot_date") == snap and row.get("workspace_id") == workspace_id and row.get("evidence") == "workspace_access" and row.get("access_right") == "Admin"}
        non_owner = any(row.get("snapshot_date") == snap and row.get("workspace_id") == workspace_id and row.get("principal_id") not in owners and row.get("access_right") not in {None, "Owner", "Admin"} for row in data["access"])
        non_owner = non_owner or any(
            row.get("workspace_id") == workspace_id
            and row.get("observation_kind") != "empty"
            and row.get("principal_id") not in owners
            and _day(row.get("effective_from")) <= day.isoformat()
            and (not row.get("effective_to") or day.isoformat() <= _day(row.get("effective_to")))
            for row in data["permissions"]
        )
        eligible += 1
        if non_owner:
            shared_count += 1
    return _item("insufficient" if unknown else "available", _ratio(shared_count, eligible))


def _structure(data, day, snap, shared):
    required = data["policy"].get("required_workspace_tag")
    fabric = {row["workspace_id"]: row for row in data["fabric"] if row.get("snapshot_date") == snap}
    users = {row["user_id"]: row for row in data["users"] if row.get("snapshot_date") == snap}
    bad = eligible = unknown = 0
    for workspace_id in shared:
        if _exception_on(data["exceptions"], workspace_id, "structural_compliance", day):
            continue
        if not _has_access(data, snap, workspace_id) or workspace_id not in fabric:
            unknown += 1
            continue
        admins = [row for row in data["access"] if row.get("snapshot_date") == snap and row.get("workspace_id") == workspace_id and row.get("access_right") == "Admin" and row.get("evidence") == "workspace_access"]
        valid = any(users.get(row.get("principal_id"), {}).get("account_enabled") for row in admins)
        tags = fabric[workspace_id].get("tags") or ""
        eligible += 1
        if (not valid) or required not in tags.split(","):
            bad += 1
    return _item("insufficient" if unknown else "available", _ratio(bad, eligible))


def _sprawl(data, day, snap, shared):
    approved = set()
    for row in data["external"]:
        start = _day(row.get("effective_from") or "2026-04-01")
        end = row.get("effective_to")
        if start <= day.isoformat() and (not end or day.isoformat() <= _day(end)):
            approved.add((row.get("workspace_id"), row.get("principal_id")))
    users = {row["user_id"]: row for row in data["users"] if row.get("snapshot_date") == snap}
    sprawl = eligible = unknown = 0
    for workspace_id in shared:
        if not _has_access(data, snap, workspace_id):
            unknown += 1
            continue
        admins = [row for row in data["access"] if row.get("snapshot_date") == snap and row.get("workspace_id") == workspace_id and row.get("access_right") == "Admin" and row.get("evidence") == "workspace_access"]
        guests = [row for row in admins if (workspace_id, row.get("principal_id")) not in approved and users.get(row.get("principal_id"), {}).get("user_type") == "Guest"]
        members = [row for row in admins if (workspace_id, row.get("principal_id")) not in approved and users.get(row.get("principal_id"), {}).get("user_type") == "Member"]
        eligible += 1
        if guests or len(members) > 1:
            sprawl += 1
    return _item("available", _ratio(sprawl, eligible))


def _long(data, day):
    start = day.replace(day=1).isoformat()
    long_count = eligible = unknown = 0
    for row in data["refreshes"]:
        if row.get("status") != "Completed" or not (start <= _day(row.get("start_time")) <= day.isoformat()):
            continue
        if not row.get("start_time") or not row.get("end_time"):
            unknown += 1
            continue
        threshold = float((data["freshness"].get(row.get("model_id")) or {}).get("duration_threshold_minutes") or 0)
        duration = (datetime.fromisoformat(str(row["end_time"]).replace("Z", "")) - datetime.fromisoformat(str(row["start_time"]).replace("Z", ""))).total_seconds() / 60
        eligible += 1
        if duration > threshold:
            long_count += 1
    return _item("insufficient" if unknown else ("available" if eligible else "not_applicable"), _ratio(long_count, eligible))


def _reuse(data, day, snap):
    reports = [row for row in data["reports"] if row.get("snapshot_date") == snap]
    reused = eligible = 0
    for model in [row for row in data["models"] if row.get("snapshot_date") == snap]:
        bound = {row["report_id"] for row in reports if row.get("dataset_id") == model["model_id"]}
        if _exception_on(data["exceptions"], model.get("workspace_id"), "single_report_model", day) or not bound:
            continue
        eligible += 1
        if len(bound) >= 2:
            reused += 1
    return _item("available" if eligible else "not_applicable", _ratio(reused, eligible))


def _gateway(data, snap):
    dependent = eligible = 0
    for model in [row for row in data["models"] if row.get("snapshot_date") == snap]:
        if data["architecture"].get(model["model_id"]) != "cloud_preferred":
            continue
        eligible += 1
        if model.get("gateway_id"):
            dependent += 1
    return _item("available" if eligible else "not_applicable", _ratio(dependent, eligible))


def _availability(data, config, day):
    start = datetime.fromisoformat(day.replace(day=1).isoformat() + "T00:00:00")
    end = datetime.fromisoformat(day.isoformat() + "T23:59:59")
    expected = int((end - start).total_seconds() // 60) + 1
    gateways = sorted({row["gateway_id"] for row in data["intervals"]})
    available = observed = unknown = maintenance = missing = 0
    for gateway_id in gateways:
        covered = 0
        for row in data["intervals"]:
            if row.get("gateway_id") != gateway_id:
                continue
            interval_start = datetime.fromisoformat(str(row["interval_start"]).replace("Z", ""))
            interval_end = datetime.fromisoformat(str(row["interval_end"]).replace("Z", ""))
            if interval_end <= start or interval_start > end:
                continue
            minutes = int((min(interval_end, end) - max(interval_start, start)).total_seconds() // 60)
            covered += minutes
            if row.get("state") == "maintenance":
                maintenance += minutes
            elif row.get("state") == "available":
                available += minutes
                observed += minutes
            elif row.get("state") == "unavailable":
                observed += minutes
            else:
                unknown += minutes
        missing += max(expected - covered, 0)
    net = expected * len(gateways) - maintenance
    if net and (unknown + missing) / net > config["gateway_unknown_limit"]:
        return _item("insufficient", None)
    return _item("available", None if not observed else available / observed)


def _endorsed(data, config, day, month_complete, views):
    if not month_complete:
        return _item("insufficient", None)
    endorsed = eligible = unknown = 0
    for event in views:
        history = [row for row in data["reports"] if row.get("report_id") == event.get("report_id") and row.get("snapshot_date") <= _day(event.get("creation_time"))]
        if not history:
            unknown += 1
            continue
        value = sorted(history, key=lambda row: row["snapshot_date"])[-1].get("endorsement")
        if value not in (None, "") and value not in config["endorsed_values"]:
            unknown += 1
            continue
        eligible += 1
        if value in config["endorsed_values"]:
            endorsed += 1
    return _item("insufficient" if unknown else ("available" if eligible else "not_applicable"), _ratio(endorsed, eligible))


def _concentration(data, config, day, snap, shared, month_complete, views):
    if not month_complete:
        return _item("insufficient", None)
    eligible = sorted({row["workspace_id"] for row in data["reports"] if row.get("snapshot_date") == snap and row.get("workspace_id") in shared})
    counts = {workspace_id: 0 for workspace_id in eligible}
    for event in views:
        if event.get("workspace_id") in counts:
            counts[event["workspace_id"]] += 1
    total = sum(counts.values())
    if not total:
        return _item("not_applicable", None)
    ranked = sorted(eligible, key=lambda workspace_id: (-counts[workspace_id], workspace_id))
    k = max(1, int(math.floor(config["concentration_fraction"] * len(eligible) + 0.5)))
    cutoff = counts[ranked[k - 1]]
    top = ranked[:k] if cutoff == 0 else [workspace_id for workspace_id in ranked if counts[workspace_id] >= cutoff]
    return _item("available", sum(counts[workspace_id] for workspace_id in top) / total)


def _cost(data, day, month_complete, users):
    start = day.replace(day=1).isoformat()
    end = day.isoformat()
    license_rows = [row for row in data["license_spend"] if row.get("period_start") == start and row.get("period_end") == end]
    capacity_rows = [row for row in data["capacity_spend"] if row.get("period_start") == start and row.get("period_end") == end]
    if not license_rows or not capacity_rows:
        return _item("unavailable", None)
    if not month_complete:
        return _item("insufficient", None)
    spend = sum(float(row.get("amount_demonstration_dollars") or 0) for row in license_rows + capacity_rows)
    if users == 0:
        return _item("unavailable", None)
    return _item("available", spend / users)


def _unused_cost(data, config, day, hours):
    start = day.replace(day=1).isoformat()
    end = day.isoformat()
    spend_rows = [row for row in data["capacity_spend"] if row.get("period_start") == start and row.get("period_end") == end]
    provisioned = sum(int(row.get("provisioned_minutes") or 0) for row in hours)
    observed_time = sum(int(row.get("provisioned_minutes") or 0) for row in hours if row.get("telemetry_observed"))
    if not spend_rows:
        return _item("unavailable", None)
    if provisioned and observed_time / provisioned < 1 - config["capacity_unobserved_limit"]:
        return _item("insufficient", None)
    estimate = expenditure = 0.0
    for spend in spend_rows:
        amount = float(spend.get("amount_demonstration_dollars") or 0)
        cap_hours = [row for row in hours if row.get("capacity_id") == spend.get("capacity_id")]
        cap_provisioned = sum(int(row.get("provisioned_minutes") or 0) for row in cap_hours)
        idle = sum(int(row.get("provisioned_minutes") or 0) for row in cap_hours if row.get("telemetry_observed") and float(row.get("utilization_pct") or 0) < config["idle_utilization_below"])
        chargeable = max(idle - config["headroom_fraction"] * cap_provisioned, 0)
        estimate += 0 if not cap_provisioned else amount * chargeable / cap_provisioned
        expenditure += amount
    return _item("available", None if not expenditure else estimate / expenditure)


def _workload(data, config, day, snap, shared):
    requirements = {row["workspace_id"]: row for row in data["workloads"]}
    capacities = {row["capacity_id"]: row for row in data["capacities"] if row.get("snapshot_date") == snap}
    extracted = {row.get("user_id") for row in data["licenses"] if row.get("snapshot_date") == snap}
    licensed = {row.get("user_id") for row in data["licenses"] if row.get("snapshot_date") == snap and row.get("sku_part_number") == "POWER_BI_PRO"}
    aligned = eligible = unknown = unclassified = 0
    for workspace_id in shared:
        requirement = requirements.get(workspace_id)
        if requirement is None:
            unclassified += 1
            continue
        if _exception_on(data["exceptions"], workspace_id, "workload_placement", day):
            continue
        if not _has_access(data, snap, workspace_id):
            unknown += 1
            continue
        fabric = next(row for row in data["fabric"] if row.get("snapshot_date") == snap and row.get("workspace_id") == workspace_id)
        capacity_id = fabric.get("capacity_id")
        capacity = capacities.get(capacity_id) if capacity_id else None
        active = bool(capacity and capacity.get("state") == "Active")
        placement = requirement.get("capacity_placement")
        placement_ok = (not capacity_id) if placement == "shared_only" else (active if placement == "dedicated" else ((not capacity_id) or active))
        license_ok = True
        license_unknown = False
        if requirement.get("license_requirement") == "named_user_power_bi":
            principals = [row.get("principal_id") for row in data["access"] if row.get("snapshot_date") == snap and row.get("workspace_id") == workspace_id and row.get("evidence") == "workspace_access" and row.get("principal_type") == "User"]
            for principal in principals:
                if principal not in extracted:
                    license_unknown = True
                elif principal not in licensed:
                    license_ok = False
        if license_unknown:
            unknown += 1
            continue
        eligible += 1
        if placement_ok and license_ok:
            aligned += 1
    if unknown or (shared and unclassified / len(shared) > config["unclassified_workspace_limit"]):
        return _item("insufficient", _ratio(aligned, eligible))
    return _item("available" if eligible else "not_applicable", _ratio(aligned, eligible))
