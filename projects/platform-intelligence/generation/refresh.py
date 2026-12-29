"""Refresh attempts. DirectQuery models are omitted. The transport later keeps the latest 60."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from generation.calendar import END, START, each_day
from generation.population import eid


def _stamp(day: date, hour: int, minute: int = 0) -> str:
    return datetime(day.year, day.month, day.day, hour, minute).strftime("%Y-%m-%dT%H:%M:%SZ")


def _row(model_id: str, start: str, end: str | None, status: str) -> dict:
    record = {
        "refreshType": "Scheduled",
        "requestId": eid(f"{model_id}-{start}-{status}"),
        "startTime": start,
        "status": status,
    }
    if end:
        record["endTime"] = end
    return record


def build_refreshes(world: dict) -> dict[str, list[dict]]:
    grouped: dict[str, list[dict]] = {}
    for model in world["models"]:
        if model["mode"] != "import":
            continue
        rows = []
        key = model["key"]
        created = date.fromisoformat(model["created"][:10])
        if key == "model-failed-long" and created <= date(2026, 8, 10):
            rows.append(_row(model["id"], "2026-08-10T01:00:00Z", "2026-08-10T03:30:00Z", "Failed"))
        for day in each_day(START, END):
            if day < created:
                continue
            if key == "model-stale" and date(2026, 7, 15) <= day <= date(2026, 8, 31):
                continue
            if key == "model-truncated" and day.month == 9:
                for hour in (1, 9, 17):
                    start = _stamp(day, hour)
                    rows.append(_row(model["id"], start, _stamp(day, hour, 12), "Completed"))
                continue
            if key in {"model-truncated", "model-failed-long", "model-unbound", "model-gateway-required", "model-cloud-gateway", "model-missing-source", "model-single-exception", "model-cloud-clean"} and day.weekday() != 0:
                if not key.startswith("model-bg-"):
                    continue
            if key.startswith("model-bg-") and day.weekday() != 0:
                continue
            if key == "model-long":
                rows.append(_row(model["id"], _stamp(day, 1), _stamp(day, 2, 30), "Completed"))
                continue
            if key == "model-short":
                rows.append(_row(model["id"], _stamp(day, 3), _stamp(day, 3, 5), "Completed"))
                continue
            if key == "model-unknown":
                rows.append(_row(model["id"], _stamp(day, 2), _stamp(day, 2, 8), "Completed"))
                if day in {date(2026, 6, 30), date(2026, 7, 31), date(2026, 8, 31), date(2026, 9, 30), date(2026, 10, 31), date(2026, 11, 30), date(2026, 12, 15)}:
                    rows.append(_row(model["id"], _stamp(day, 23), None, "Unknown"))
                continue
            if key == "model-fresh":
                rows.append(_row(model["id"], _stamp(day, 2), _stamp(day, 2, 10), "Completed"))
                rows.append(_row(model["id"], _stamp(day, 14), _stamp(day, 14, 8), "Completed"))
                if day in {date(2026, 8, 18), date(2026, 8, 19), date(2026, 8, 20), date(2026, 11, 12), date(2026, 11, 13)}:
                    rows.append(_row(model["id"], _stamp(day, 18), _stamp(day, 18, 20), "Failed"))
                continue
            rows.append(_row(model["id"], _stamp(day, 4), _stamp(day, 4, 15), "Completed"))
        if START <= created <= END and not any(row["startTime"][:10] == created.isoformat() and row["status"] == "Completed" for row in rows):
            rows.append(_row(model["id"], _stamp(created, 4), _stamp(created, 4, 15), "Completed"))
        rows.sort(key=lambda item: item["startTime"])
        grouped[model["id"]] = rows
    return grouped
