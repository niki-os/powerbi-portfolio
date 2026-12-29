"""Independent Inventory Hygiene diagnostic expectations from Silver evidence.

This module does not import platform_intelligence.gold.inventory_diagnostics
or platform_intelligence.gold.kpis.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path

import pyarrow.parquet as pq


def _rows(path: Path) -> list[dict]:
    table = pq.read_table(path)
    if table.num_rows == 0 or table.column_names == ["_empty"]:
        return []
    return table.to_pylist()


def _day(value) -> str | None:
    if not value:
        return None
    return str(value)[:10]


def age_bucket(age_days: int | None) -> str:
    if age_days is None or age_days < 0:
        return "unknown"
    if age_days <= 30:
        return "le_30"
    if age_days <= 60:
        return "d31_60"
    if age_days <= 90:
        return "d61_90"
    if age_days <= 180:
        return "d91_180"
    if age_days <= 365:
        return "d181_365"
    return "gt_365"


def _snapshot(rows: list[dict], assessment: date) -> str | None:
    dates = sorted({row["snapshot_date"] for row in rows if row.get("snapshot_date") and row["snapshot_date"] <= assessment.isoformat()})
    return dates[-1] if dates else None


def _shared(workspaces, fabric, snap) -> set[str]:
    overlay = {row["workspace_id"]: row for row in fabric if row.get("snapshot_date") == snap}
    shared = set()
    for row in workspaces:
        if row.get("snapshot_date") != snap:
            continue
        kind = (overlay.get(row["workspace_id"]) or row).get("workspace_type") or row.get("workspace_type")
        state = (overlay.get(row["workspace_id"]) or row).get("state") or row.get("state")
        if kind == "Personal" or state == "Deleted":
            continue
        shared.add(row["workspace_id"])
    return shared


def _lifecycle(rows, content_id, assessment: date):
    matched = []
    for row in rows:
        if row.get("content_id") != content_id:
            continue
        start = _day(row.get("effective_from"))
        end = _day(row.get("effective_to"))
        if start and start <= assessment.isoformat() and (not end or assessment.isoformat() <= end):
            matched.append(row)
    return sorted(matched, key=lambda row: row.get("effective_from") or "")[-1] if matched else None


def _owners(rows, item_id, assessment: date):
    matched = []
    for row in rows:
        if row.get("item_id") != item_id:
            continue
        start = _day(row.get("effective_from"))
        end = _day(row.get("effective_to"))
        if start and start <= assessment.isoformat() and (not end or assessment.isoformat() <= end):
            matched.append(row)
    return matched


def _owner_valid(owner) -> bool:
    return owner.get("owner_status") == "active" and owner.get("owner_kind") in {"user", "service", "group"}


def _owner_invalid(owner) -> bool:
    return owner.get("owner_status") in {"departed", "disabled", "absent"} or owner.get("owner_kind") == "none"


def _day_available(coverage, day: date, cutoff: str) -> bool:
    row = coverage.get(day.isoformat())
    if not row or not row.get("covered"):
        return False
    available = row.get("available_at")
    return not available or available <= cutoff


def recompute(silver_dir: Path, config: dict) -> dict:
    data = {
        "workspaces": _rows(silver_dir / "workspace_snapshot.parquet"),
        "fabric": _rows(silver_dir / "fabric_workspace_snapshot.parquet"),
        "reports": _rows(silver_dir / "report_snapshot.parquet"),
        "models": _rows(silver_dir / "model_snapshot.parquet"),
        "lifecycle": _rows(silver_dir / "content_lifecycle.parquet"),
        "ownership": _rows(silver_dir / "ownership.parquet"),
        "activity": _rows(silver_dir / "activity_event.parquet"),
        "coverage": {row["activity_date"]: row for row in _rows(silver_dir / "activity_coverage_day.parquet")},
        "refreshes": _rows(silver_dir / "refresh_attempt.parquet"),
        "extracts": _rows(silver_dir / "refresh_extract.parquet"),
        "freshness": {row["model_id"]: row for row in _rows(silver_dir / "freshness_requirement.parquet")},
    }
    runs = config.get("assessment_runs") or [
        {"assessment_date": day, "assessment_version": config["assessment_version"], "evidence_cutoff": config["publication_time"]}
        for day in config["assessment_dates"]
    ]
    observation = int(config["unused_observation_days"])
    out = {}
    for run in runs:
        assessment = date.fromisoformat(run["assessment_date"])
        cutoff = run.get("evidence_cutoff") or "9999-12-31T00:00:00Z"
        snap = _snapshot(data["workspaces"], assessment)
        shared = _shared(data["workspaces"], data["fabric"], snap)
        window_start = assessment - timedelta(days=observation - 1)
        complete = all(_day_available(data["coverage"], window_start + timedelta(days=offset), cutoff) for offset in range(observation))
        try:
            from validation.reference_consumption import attributed_events, coverage_complete, inactivity_bucket, window_sets
        except ImportError:
            from reference_consumption import attributed_events, coverage_complete, inactivity_bucket, window_sets

        attributions = attributed_events(data["activity"], data["reports"], assessment, data["coverage"], cutoff, _day_available)
        viewed, used_models = window_sets(attributions, window_start, assessment)
        by_item = {}
        for row in attributions:
            by_item.setdefault(row["item_id"], []).append(row)
        reports = [row for row in data["reports"] if row.get("snapshot_date") == snap]
        models = [row for row in data["models"] if row.get("snapshot_date") == snap]
        unused = eligible = new = insufficient = outside = 0
        orphans = assessed = no_employee = non_person = missing_owner = 0
        buckets = {}
        inactivity_buckets = {}
        never_consumed = exact_inactivity = bounded_inactivity = unknown_inactivity = 0
        for kind, item_id, workspace_id in (
            [("report", row["report_id"], row.get("workspace_id")) for row in reports]
            + [("semantic_model", row["model_id"], row.get("workspace_id")) for row in models]
        ):
            life = _lifecycle(data["lifecycle"], item_id, assessment)
            created = _day(None if not life else life.get("created_at"))
            age = None if not created else (assessment - date.fromisoformat(created)).days
            buckets[age_bucket(age)] = buckets.get(age_bucket(age), 0) + 1
            item_events = sorted(by_item.get(item_id, []), key=lambda row: row.get("creation_time") or "")
            last_day = _day(item_events[-1]["creation_time"]) if item_events else None
            created_date = None if not created else date.fromisoformat(created)
            lifetime_complete = bool(created_date and coverage_complete(data["coverage"], created_date, assessment, cutoff, _day_available))
            exact_days = None
            minimum_days = None
            evidence = "unknown"
            if last_day and coverage_complete(data["coverage"], date.fromisoformat(last_day), assessment, cutoff, _day_available):
                exact_days = (assessment - date.fromisoformat(last_day)).days
                evidence = "exact"
            elif not item_events and lifetime_complete:
                exact_days = (assessment - created_date).days
                evidence = "never_consumed"
                never_consumed += 1
            else:
                trailing = assessment
                while created_date and trailing >= created_date and _day_available(data["coverage"], trailing, cutoff):
                    trailing -= timedelta(days=1)
                trailing_start = trailing + timedelta(days=1)
                if _day_available(data["coverage"], assessment, cutoff) and (created_date is None or trailing_start <= assessment):
                    later = [row for row in item_events if _day(row.get("creation_time")) and _day(row.get("creation_time")) >= trailing_start.isoformat()]
                    if not later and (created_date is None or trailing_start >= created_date):
                        minimum_days = (assessment - trailing).days
                        evidence = "bounded"
                    else:
                        evidence = "insufficient_evidence"
                else:
                    evidence = "insufficient_evidence"
            bucket_key = inactivity_bucket(exact_days, minimum_days, evidence)
            inactivity_buckets[bucket_key] = inactivity_buckets.get(bucket_key, 0) + 1
            if evidence in {"exact", "never_consumed"}:
                exact_inactivity += 1
            elif evidence == "bounded":
                bounded_inactivity += 1
            else:
                unknown_inactivity += 1
            deleted = bool(life and _day(life.get("deleted_at")) and _day(life.get("deleted_at")) <= assessment.isoformat())
            in_scope = workspace_id in shared and not deleted
            if not in_scope:
                outside += 1
            elif life is None or not created or age is None or age < 0:
                insufficient += 1
            elif age < observation:
                new += 1
            elif not complete:
                insufficient += 1
            else:
                eligible += 1
                used = item_id in viewed if kind == "report" else item_id in used_models
                if not used:
                    unused += 1
            owners = _owners(data["ownership"], item_id, assessment)
            if not in_scope:
                continue
            if not owners:
                missing_owner += 1
                no_employee += 1
                continue
            if any(_owner_valid(owner) for owner in owners):
                assessed += 1
                if not any(owner.get("owner_kind") == "user" and owner.get("owner_status") == "active" for owner in owners):
                    no_employee += 1
                    non_person += 1
                continue
            if any(not _owner_valid(owner) and not _owner_invalid(owner) for owner in owners):
                missing_owner += 1
                no_employee += 1
                continue
            assessed += 1
            orphans += 1
            no_employee += 1
        as_of = datetime.fromisoformat(assessment.isoformat() + "T23:59:59")
        stale = fresh = unknown = 0
        stale_ids = set()
        for model in models:
            requirement = data["freshness"].get(model["model_id"])
            if not requirement or not requirement.get("refresh_dependent"):
                continue
            extracts = [row for row in data["extracts"] if row.get("model_id") == model["model_id"] and row.get("snapshot_date") and row["snapshot_date"] <= assessment.isoformat()]
            successes = [
                row
                for row in data["refreshes"]
                if row.get("model_id") == model["model_id"]
                and row.get("status") == "Completed"
                and row.get("end_time")
                and datetime.fromisoformat(str(row["end_time"]).replace("Z", "")) <= as_of
            ]
            if not extracts or not successes:
                unknown += 1
                continue
            latest = max(successes, key=lambda row: row["end_time"])
            hours = (as_of - datetime.fromisoformat(str(latest["end_time"]).replace("Z", ""))).total_seconds() / 3600
            if hours > float(requirement["max_age_hours"]):
                stale += 1
                stale_ids.add(model["model_id"])
            else:
                fresh += 1
        affected = {
            row["report_id"]
            for row in reports
            if row.get("dataset_id") in stale_ids
        }
        unbound_stale = [model["model_id"] for model in models if model["model_id"] in stale_ids and not any(row.get("dataset_id") == model["model_id"] for row in reports)]
        key = run["assessment_date"] if run["assessment_version"] == config["assessment_version"] else f"{run['assessment_date']}|{run['assessment_version']}"
        out[key] = {
            "inventory_items": len(reports) + len(models),
            "unused": unused,
            "eligible": eligible,
            "new": new,
            "insufficient_usage": insufficient,
            "outside_scope": outside,
            "orphans": orphans,
            "ownership_assessed": assessed,
            "no_active_employee_owner": no_employee,
            "approved_non_person": non_person,
            "missing_ownership": missing_owner,
            "stale": stale,
            "fresh": fresh,
            "refresh_eligible": stale + fresh,
            "insufficient_refresh": unknown,
            "affected_reports": len(affected),
            "unbound_stale_models": len(unbound_stale),
            "age_buckets": buckets,
            "inactivity_buckets": inactivity_buckets,
            "never_consumed": never_consumed,
            "exact_inactivity": exact_inactivity,
            "bounded_inactivity": bounded_inactivity,
            "unknown_inactivity": unknown_inactivity,
            "activity_complete": complete,
        }
    return out
