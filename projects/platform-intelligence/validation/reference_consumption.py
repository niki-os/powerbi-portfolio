"""Independent consumption classification and attribution.

This module does not import platform_intelligence.gold.
"""

from __future__ import annotations

from datetime import date, timedelta


CONSUMPTION = {
    "ViewReport",
    "ViewDashboard",
    "DownloadReport",
    "ExportReport",
    "ExportTile",
    "PrintReport",
    "PrintDashboard",
    "AnalyzeInExcel",
    "AnalyzeInExcelReport",
    "AnalyzeInExcelDataset",
}
REPORT_AND_MODEL = {"ViewReport", "DownloadReport", "ExportReport", "PrintReport", "AnalyzeInExcelReport"}
DASHBOARD_ONLY = {"ViewDashboard", "ExportTile", "PrintDashboard"}
MAINTENANCE = {
    "RefreshDataset",
    "RefreshDatasetFromExternalApplication",
    "UpdateDataset",
    "EditDatasetProperties",
}


def _day(value) -> str | None:
    if not value:
        return None
    return str(value)[:10]


def bound_model(reports: list[dict], report_id: str | None, event_day: str | None) -> str | None:
    if not report_id or not event_day:
        return None
    history = [
        row
        for row in reports
        if row.get("report_id") == report_id and row.get("snapshot_date") and row["snapshot_date"] <= event_day
    ]
    if not history:
        return None
    return sorted(history, key=lambda row: row["snapshot_date"])[-1].get("dataset_id")


def attribute(event: dict, reports: list[dict]) -> list[tuple[str, str, str]]:
    operation = event.get("operation")
    if operation not in CONSUMPTION or operation in DASHBOARD_ONLY:
        return []
    report_id = event.get("report_id") or None
    dataset_id = event.get("dataset_id") or None
    event_day = _day(event.get("creation_time"))
    rows = []
    if operation == "AnalyzeInExcelDataset":
        if dataset_id:
            rows.append((dataset_id, "semantic_model", "direct_semantic_model"))
        return rows
    if operation == "AnalyzeInExcel":
        if report_id:
            rows.append((report_id, "report", "direct_report"))
            bound = bound_model(reports, report_id, event_day)
            if bound:
                rows.append((bound, "semantic_model", "historical_report_binding"))
            return rows
        if dataset_id:
            rows.append((dataset_id, "semantic_model", "direct_semantic_model"))
        return rows
    if operation in REPORT_AND_MODEL:
        if report_id:
            rows.append((report_id, "report", "direct_report"))
        bound = bound_model(reports, report_id, event_day)
        if bound:
            rows.append((bound, "semantic_model", "historical_report_binding"))
        elif dataset_id:
            rows.append((dataset_id, "semantic_model", "event_dataset_id"))
    return rows


def attributed_events(activity: list[dict], reports: list[dict], assessment: date, coverage: dict, cutoff: str, day_available) -> list[dict]:
    seen_events = set()
    rows = []
    seen_attr = set()
    for event in activity:
        event_id = event.get("event_id")
        if event_id in seen_events:
            continue
        when = _day(event.get("creation_time"))
        if not when or when > assessment.isoformat():
            continue
        if not day_available(coverage, date.fromisoformat(when), cutoff):
            continue
        seen_events.add(event_id)
        for item_id, item_type, method in attribute(event, reports):
            key = (event_id, item_id, method)
            if key in seen_attr:
                continue
            seen_attr.add(key)
            rows.append(
                {
                    "event_id": event_id,
                    "creation_time": event.get("creation_time"),
                    "operation": operation if (operation := event.get("operation")) else None,
                    "item_id": item_id,
                    "item_type": item_type,
                    "attribution_method": method,
                }
            )
    return rows


def window_sets(attributions: list[dict], start: date, end: date) -> tuple[set[str], set[str]]:
    reports = set()
    models = set()
    for row in attributions:
        when = _day(row.get("creation_time"))
        if not when or when < start.isoformat() or when > end.isoformat():
            continue
        if row["item_type"] == "report":
            reports.add(row["item_id"])
        else:
            models.add(row["item_id"])
    return reports, models


def coverage_complete(coverage, start: date, end: date, cutoff: str, day_available) -> bool:
    cursor = start
    while cursor <= end:
        if not day_available(coverage, cursor, cutoff):
            return False
        cursor += timedelta(days=1)
    return True


def inactivity_bucket(exact_days: int | None, minimum_days: int | None, evidence: str) -> str:
    if evidence in {"exact", "never_consumed"} and exact_days is not None and exact_days >= 0:
        if exact_days <= 30:
            return "le_30"
        if exact_days <= 60:
            return "d31_60"
        if exact_days <= 90:
            return "d61_90"
        if exact_days <= 180:
            return "d91_180"
        if exact_days <= 365:
            return "d181_365"
        return "gt_365"
    if evidence == "bounded" and minimum_days is not None:
        if minimum_days >= 366:
            return "gt_365"
        if minimum_days >= 180:
            return "at_least_180"
        if minimum_days >= 90:
            return "at_least_90"
    return "unknown"
