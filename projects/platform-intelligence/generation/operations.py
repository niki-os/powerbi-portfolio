"""Incidents, gateway intervals, and hourly capacity observations."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from generation.calendar import END, START, each_day
from generation.population import eid


def _hours():
    for day in each_day(START, END):
        for hour in range(24):
            yield day, hour


def build_capacity(world: dict) -> list[dict]:
    rows = []
    for capacity in world["capacities"]:
        for day, hour in _hours():
            if capacity["suspended_from"] and date.fromisoformat(capacity["suspended_from"]) <= day:
                continue
            if capacity["key"] == "cap-operations" and day == date(2026, 6, 3):
                continue
            stamp = datetime(day.year, day.month, day.day, hour).strftime("%Y-%m-%dT%H:%M:%SZ")
            utilization = 45
            if capacity["key"] == "cap-finance" and stamp == "2026-06-01T00:00:00Z":
                utilization = 20
            elif capacity["key"] == "cap-finance" and stamp == "2026-06-01T01:00:00Z":
                utilization = 80
            elif capacity["key"] == "cap-operations":
                utilization = 8 if day.month < 10 else 18
            elif capacity["key"] == "cap-commercial":
                utilization = 15
            elif capacity["key"] == "cap-platform" and day.month == 11 and hour in {13, 14, 15}:
                utilization = 95
            elif capacity["key"] == "cap-platform" and day.month == 12:
                utilization = 40
            rejected = 2 if capacity["key"] == "cap-platform" and day.month == 11 and hour in {13, 14, 15} else 0
            delayed = 3 if capacity["key"] == "cap-platform" and day.month == 10 and hour == 13 else 0
            if capacity["key"] == "cap-operations" and stamp == "2026-06-02T00:00:00Z":
                rows.append(
                    {
                        "background_operations": 0,
                        "capacity_id": capacity["id"],
                        "delayed_operations": 0,
                        "eligible_operations": 0,
                        "hour_start": stamp,
                        "interactive_operations": 0,
                        "normal_operations": 0,
                        "observed_minutes": 0,
                        "provisioned_minutes": 60,
                        "rejected_operations": 0,
                        "telemetry_observed": False,
                        "utilization_pct": 0,
                    }
                )
                continue
            eligible = 20
            normal = eligible - delayed - rejected
            rows.append(
                {
                    "background_operations": eligible // 3,
                    "capacity_id": capacity["id"],
                    "delayed_operations": delayed,
                    "eligible_operations": eligible,
                    "hour_start": stamp,
                    "interactive_operations": eligible - (eligible // 3),
                    "normal_operations": normal,
                    "observed_minutes": int(utilization * 60 / 100),
                    "provisioned_minutes": 60,
                    "rejected_operations": rejected,
                    "telemetry_observed": True,
                    "utilization_pct": utilization,
                }
            )
    return rows


def build_gateway(world: dict) -> list[dict]:
    rows = []
    indexes = {gateway["key"]: gateway for gateway in world["gateways"]}
    for key in ("gw-east", "gw-west"):
        gateway = indexes[key]
        for day, hour in _hours():
            start = datetime(day.year, day.month, day.day, hour)
            if key == "gw-west" and day == date(2026, 5, 2) and hour <= 2:
                state = "unknown"
            elif key == "gw-east" and day == date(2026, 8, 20) and hour <= 15:
                state = "unavailable"
            elif key == "gw-east" and day == date(2026, 9, 5) and 1 <= hour <= 4:
                state = "maintenance"
            elif key == "gw-west" and day == date(2026, 11, 3) and hour <= 5:
                state = "unavailable"
            elif key == "gw-west" and day == date(2026, 11, 5) and hour <= 1:
                state = "unknown"
            else:
                state = "available"
            end = start + timedelta(hours=1)
            rows.append(
                {
                    "gateway_id": gateway["id"],
                    "interval_end": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "interval_start": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "state": state,
                }
            )
    return rows


def build_incidents() -> list[dict]:
    specs = [
        ("INC-001", "2026-07-08T09:00:00Z", "2026-07-09T11:00:00Z", 2, "refresh", "resolved", None),
        ("INC-002", "2026-07-12T09:00:00Z", "2026-07-12T10:00:00Z", 3, "content", "resolved", None),
        ("INC-003", "2026-07-08T09:30:00Z", "2026-07-09T11:00:00Z", 2, "refresh", "resolved", "INC-001"),
        ("INC-004", "2026-11-20T08:00:00Z", "2026-12-05T16:00:00Z", 1, "platform", "resolved", None),
        ("INC-005", "2026-08-20T00:00:00Z", "2026-08-20T18:00:00Z", 2, "gateway", "resolved", None),
        ("INC-006", "2026-06-02T10:00:00Z", "2026-06-02T12:00:00Z", 3, "content", "resolved", None),
        ("INC-007", "2026-06-18T10:00:00Z", "2026-06-19T10:00:00Z", 2, "refresh", "resolved", None),
        ("INC-008", "2026-08-03T07:00:00Z", "2026-08-04T07:00:00Z", 2, "gateway", "resolved", None),
        ("INC-009", "2026-09-09T07:00:00Z", "2026-09-09T09:00:00Z", 3, "access", "resolved", None),
        ("INC-010", "2026-09-16T07:00:00Z", "2026-09-17T07:00:00Z", 2, "refresh", "resolved", None),
        ("INC-011", "2026-10-05T07:00:00Z", "2026-10-05T08:00:00Z", 4, "content", "resolved", None),
        ("INC-012", "2026-10-21T07:00:00Z", "2026-10-22T07:00:00Z", 2, "capacity", "resolved", None),
        ("INC-013", "2026-11-02T07:00:00Z", "2026-11-02T12:00:00Z", 3, "capacity", "resolved", None),
        ("INC-014", "2026-11-11T07:00:00Z", "2026-11-12T07:00:00Z", 2, "capacity", "resolved", None),
        ("INC-015", "2026-04-14T07:00:00Z", "2026-04-14T09:00:00Z", 3, "content", "resolved", None),
        ("INC-016", "2026-05-06T07:00:00Z", "2026-05-06T10:00:00Z", 2, "refresh", "resolved", None),
        ("INC-017", "2026-05-20T07:00:00Z", "2026-05-20T08:00:00Z", 4, "content", "resolved", None),
        ("INC-018", "2026-12-02T07:00:00Z", "2026-12-02T15:00:00Z", 2, "capacity", "resolved", None),
        ("INC-019", "2026-12-10T07:00:00Z", None, 3, "content", "open", None),
        ("INC-020", "2026-08-28T07:00:00Z", "2026-09-02T07:00:00Z", 2, "ownership", "resolved", None),
    ]
    rows = []
    for incident_id, opened, resolved, severity, category, status, duplicate in specs:
        row = {
            "category": category,
            "incident_id": incident_id,
            "opened_time": opened,
            "severity": severity,
            "status": status,
        }
        if resolved:
            row["resolved_time"] = resolved
        if duplicate:
            row["duplicate_of"] = duplicate
        rows.append(row)
    return rows
