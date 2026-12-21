"""Evaluate the four approved critical conditions from Silver evidence."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pyarrow.parquet as pq


def _rows(path: Path) -> list[dict]:
    table = pq.read_table(path)
    if table.num_rows == 0 or table.column_names == ["_empty"]:
        return []
    return table.to_pylist()


def _dt(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _snapshot_on_or_before(rows: list[dict], assessment_date: str, field: str = "snapshot_date") -> str | None:
    dates = sorted({row.get(field) for row in rows if row.get(field) and row.get(field) <= assessment_date})
    return dates[-1] if dates else None


def evaluate_conditions(silver_dir: Path, assessments: list[dict], config: dict) -> list[dict]:
    incidents = _rows(silver_dir / "incident.parquet")
    hours = _rows(silver_dir / "capacity_hour.parquet")
    intervals = _rows(silver_dir / "gateway_interval.parquet")
    access = _rows(silver_dir / "access_assignment.parquet")
    extracts = _rows(silver_dir / "access_extract.parquet")
    users = _rows(silver_dir / "user_snapshot.parquet")
    fabric = _rows(silver_dir / "fabric_workspace_snapshot.parquet")
    approved = _rows(silver_dir / "approved_external_admin.parquet")
    definitions = {row["condition_id"]: row for row in config["critical_conditions"]}
    results = []
    for assessment in assessments:
        results.append(_open_severity(assessment, incidents, definitions["open_severity_1_incident"], config))
        results.append(_rejected(assessment, hours, definitions["excessive_rejected_capacity_operations"], config))
        results.append(_outage(assessment, intervals, definitions["significant_production_gateway_outage"], config))
        results.append(
            _guest_admin(
                assessment,
                access,
                extracts,
                users,
                fabric,
                approved,
                definitions["unauthorized_guest_administrator"],
                config,
            )
        )
    return results


def _base(assessment, definition, config, status, sufficient, observed, entities, evidence, resolution):
    return {
        "condition_id": definition["condition_id"],
        "assessment_date": assessment["assessment_date"],
        "assessment_version": assessment["assessment_version"],
        "trigger_status": status,
        "evidence_sufficiency": "sufficient" if sufficient else "insufficient",
        "threshold": definition.get("threshold", definition.get("threshold_hours")),
        "observed_value": observed,
        "applicable_cap": definition["cap"],
        "contributing_entities": entities,
        "triggering_evidence": evidence,
        "resolution_evidence": resolution,
        "scoring_configuration_version": config["configuration_id"],
        "evidence_cutoff": assessment.get("evidence_cutoff"),
    }


def _cutoff(assessment) -> datetime:
    cutoff = assessment.get("evidence_cutoff")
    if cutoff:
        return _dt(cutoff)
    return _dt(assessment["assessment_date"] + "T23:59:59Z")


def _open_severity(assessment, incidents, definition, config):
    if not incidents:
        return _base(assessment, definition, config, "unevaluated", False, None, "", "Incident evidence is missing.", "")
    cutoff = _cutoff(assessment)
    open_rows = []
    resolved_rows = []
    for row in incidents:
        if row.get("duplicate_of"):
            continue
        if int(row.get("severity") or 0) != 1:
            continue
        opened = _dt(row.get("opened_time"))
        resolved = _dt(row.get("resolved_time"))
        if opened is None or opened >= cutoff:
            continue
        if resolved is None or resolved >= cutoff:
            open_rows.append(row)
        else:
            resolved_rows.append(row)
    if open_rows:
        ids = ",".join(row["incident_id"] for row in open_rows)
        return _base(assessment, definition, config, "triggered", True, len(open_rows), ids, "Severity-1 incident open at the assessment cutoff.", "")
    resolution = ",".join(f"{row['incident_id']} resolved {row.get('resolved_time')}" for row in resolved_rows)
    return _base(assessment, definition, config, "not_triggered", True, 0, "", "No severity-1 incident is open at the assessment cutoff.", resolution)


def _rejected(assessment, hours, definition, config):
    if not hours:
        return _base(assessment, definition, config, "unevaluated", False, None, "", "Capacity telemetry is missing.", "")
    month = assessment["assessment_date"][:7]
    end = assessment["assessment_date"]
    totals: dict[str, float] = {}
    observed = False
    for row in hours:
        stamp = row.get("hour_start") or ""
        if not stamp.startswith(month) or stamp[:10] > end:
            continue
        observed = True
        totals[row["capacity_id"]] = totals.get(row["capacity_id"], 0.0) + float(row.get("rejected_operations") or 0.0)
    if not observed:
        return _base(assessment, definition, config, "unevaluated", False, None, "", "No capacity hours are present for the assessment period.", "")
    total = sum(totals.values())
    entities = ",".join(f"{capacity_id}:{count:g}" for capacity_id, count in sorted(totals.items()) if count)
    if total > definition["threshold"]:
        return _base(assessment, definition, config, "triggered", True, total, entities, "Rejected operations exceed the approved monthly threshold.", "")
    return _base(assessment, definition, config, "not_triggered", True, total, entities, "Rejected operations do not exceed the approved monthly threshold.", "")


def _outage(assessment, intervals, definition, config):
    if not intervals:
        return _base(assessment, definition, config, "unevaluated", False, None, "", "Gateway interval evidence is missing.", "")
    month = assessment["assessment_date"][:7]
    end = assessment["assessment_date"]
    by_gateway: dict[str, list[dict]] = {}
    unknown = 0
    observed = 0
    for row in intervals:
        stamp = row.get("interval_start") or ""
        if not stamp.startswith(month) or stamp[:10] > end:
            continue
        observed += 1
        if row.get("state") == "unknown":
            unknown += 1
        by_gateway.setdefault(row["gateway_id"], []).append(row)
    if not observed:
        return _base(assessment, definition, config, "unevaluated", False, None, "", "No gateway intervals are present for the assessment period.", "")
    longest = 0.0
    trigger = None
    for gateway_id, rows in by_gateway.items():
        rows = sorted(rows, key=lambda item: item["interval_start"])
        streak_start = None
        streak_end = None
        for row in rows:
            if row.get("state") == "unavailable":
                if streak_start is None:
                    streak_start = row["interval_start"]
                streak_end = row["interval_end"]
            else:
                if streak_start is not None:
                    duration = (_dt(streak_end) - _dt(streak_start)).total_seconds() / 3600
                    if duration > longest:
                        longest = duration
                        trigger = (gateway_id, streak_start, streak_end, duration)
                    streak_start = None
        if streak_start is not None:
            duration = (_dt(streak_end) - _dt(streak_start)).total_seconds() / 3600
            if duration > longest:
                longest = duration
                trigger = (gateway_id, streak_start, streak_end, duration)
    if unknown and unknown / observed > 0.05 and (trigger is None or trigger[3] <= definition["threshold_hours"]):
        return _base(assessment, definition, config, "unevaluated", False, longest, "", "Gateway observation gaps prevent confirming that no significant outage occurred.", "")
    if trigger and trigger[3] > definition["threshold_hours"]:
        evidence = f"{trigger[0]} unavailable from {trigger[1]} to {trigger[2]} ({trigger[3]} hours)."
        return _base(assessment, definition, config, "triggered", True, trigger[3], trigger[0], evidence, "")
    return _base(assessment, definition, config, "not_triggered", True, longest, "", "No continuous production gateway outage exceeds the approved duration.", "")


def _guest_admin(assessment, access, extracts, users, fabric, approved, definition, config):
    snap = _snapshot_on_or_before(fabric, assessment["assessment_date"])
    user_snap = _snapshot_on_or_before(users, assessment["assessment_date"])
    if snap is None or user_snap is None:
        return _base(assessment, definition, config, "unevaluated", False, None, "", "Workspace or user snapshot evidence is missing.", "")
    governed = [
        row
        for row in fabric
        if row.get("snapshot_date") == snap
        and row.get("workspace_type") != "Personal"
        and definition["governed_tag"] in (row.get("tags") or "")
    ]
    extract_ids = {row["workspace_id"] for row in extracts if row.get("snapshot_date") == snap}
    missing = [row["workspace_id"] for row in governed if row["workspace_id"] not in extract_ids]
    guests = {row["user_id"] for row in users if row.get("snapshot_date") == user_snap and row.get("user_type") == "Guest"}
    approved_pairs = {
        (row["workspace_id"], row["principal_id"])
        for row in approved
        if (row.get("effective_from") or "0000-00-00") <= assessment["assessment_date"]
        and (not row.get("effective_to") or row["effective_to"] >= assessment["assessment_date"])
    }
    triggers = []
    for row in access:
        if row.get("snapshot_date") != snap or row.get("evidence") != "workspace_access":
            continue
        if row.get("access_right") != "Admin":
            continue
        if row.get("principal_id") not in guests:
            continue
        if (row["workspace_id"], row["principal_id"]) in approved_pairs:
            continue
        if row["workspace_id"] not in {item["workspace_id"] for item in governed}:
            continue
        triggers.append(f"{row['workspace_id']}:{row['principal_id']}")
    if triggers:
        return _base(
            assessment,
            definition,
            config,
            "triggered",
            True,
            len(triggers),
            ",".join(triggers),
            "Unapproved guest administrator observed on a governed workspace.",
            "",
        )
    if missing:
        return _base(
            assessment,
            definition,
            config,
            "unevaluated",
            False,
            None,
            ",".join(missing),
            "Missing access evidence is not proof that no unauthorized guest administrator exists.",
            "",
        )
    resolution = "No unapproved guest administrator is present on the assessment snapshot."
    return _base(assessment, definition, config, "not_triggered", True, 0, "", resolution, resolution)
