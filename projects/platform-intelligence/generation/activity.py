"""Deterministic activity events. Explicit scenario events are separate from background fill."""

from __future__ import annotations

import random
from datetime import date, timedelta

from generation.calendar import ACTIVITY_GAP, END, START, each_day, snapshot_dates
from generation.inventory import parse_day, workspace_state
from generation.population import eid


def _event(identifier: str, when: str, activity: str, user: str, workspace_id: str, report_id: str, dataset_id: str) -> dict:
    return {
        "Activity": activity,
        "CreationTime": when,
        "DatasetId": dataset_id,
        "Id": identifier,
        "Operation": activity,
        "ReportId": report_id,
        "UserId": user,
        "Workload": "PowerBI",
        "WorkspaceId": workspace_id,
    }


def _lookup(world: dict):
    return {
        "reports": {row["key"]: row for row in world["reports"]},
        "models": {row["key"]: row for row in world["models"]},
        "workspaces": {row["key"]: row for row in world["workspaces"]},
        "people": {row["key"]: row for row in world["people"]},
    }


def first_observable(created: str) -> date:
    created_day = parse_day(created)
    snaps = snapshot_dates()
    if created_day <= snaps[0]:
        return created_day
    for snap in snaps:
        if snap >= created_day:
            return snap
    return created_day


def _binding(report: dict, day: date) -> str:
    current = report["bindings"][0]["model"]
    for row in report["bindings"]:
        if parse_day(row["from"]) <= day:
            current = row["model"]
    return current


def explicit_events(world: dict) -> list[dict]:
    found = _lookup(world)
    rows = []

    def add(identifier, day, hour, minute, activity, user_key, report_key):
        report = found["reports"][report_key]
        if parse_day(report["created"]) > day:
            return
        if activity == "ViewReport" and day < first_observable(report["created"]):
            return
        deleted_on = report.get("deleted_on")
        if deleted_on and day >= parse_day(deleted_on):
            return
        model = found["models"][_binding(report, day)]
        if parse_day(model["created"]) > day:
            return
        workspace = found["workspaces"][report["workspace"]]
        user = found["people"][user_key]
        rows.append(
            _event(
                identifier,
                f"{day.isoformat()}T{hour:02d}:{minute:02d}:00",
                activity,
                user["email"],
                workspace["id"],
                report["id"],
                model["id"],
            )
        )

    for index in range(5):
        add(f"evt-repeat-ada-{index}", date(2026, 6, 3), 9, index, "ViewReport", "ada", "report-old-used")
    add("evt-lina-finance", date(2026, 6, 4), 10, 0, "ViewReport", "lina", "report-old-used")
    add("evt-lina-commercial", date(2026, 6, 4), 11, 0, "ViewReport", "lina", "report-promoted")
    add("evt-before-endorsement", date(2026, 6, 10), 10, 0, "ViewReport", "dev", "report-endorse-later")
    add("evt-after-endorsement", date(2026, 10, 10), 10, 0, "ViewReport", "dev", "report-endorse-later")
    add("evt-certified-view", date(2026, 6, 11), 10, 0, "ViewReport", "ada", "report-certified")
    add("evt-promoted-view", date(2026, 8, 11), 10, 0, "ViewReport", "dev", "report-promoted")
    add("evt-plain-view", date(2026, 8, 12), 10, 0, "ViewReport", "dev", "report-plain")
    add("evt-late-use", date(2026, 10, 15), 15, 0, "ViewReport", "priya", "report-late-use")
    add("evt-new-used", date(2026, 12, 2), 9, 30, "ViewReport", "ada", "report-new-used")
    add("evt-new-create-unused", date(2026, 12, 1), 8, 0, "CreateReport", "hana", "report-new-unused")
    add("evt-new-create-used", date(2026, 12, 2), 8, 5, "CreateReport", "hana", "report-new-used")
    add("evt-downstream", date(2026, 6, 12), 12, 0, "ViewReport", "priya", "report-downstream")
    for index in range(40):
        add(f"evt-tied-a-{index:02d}", date(2026, 5, 4), 8, index % 60, "ViewReport", "cora", "report-tied-a")
        add(f"evt-tied-b-{index:02d}", date(2026, 5, 5), 8, index % 60, "ViewReport", "ben", "report-tied-b")
    for index in range(25):
        add(f"evt-july-create-{index:02d}", date(2026, 7, 6), 9, index % 60, "CreateReport", "hana", "report-reused-3")
    add("evt-july-dev-view-1", date(2026, 7, 6), 12, 0, "ViewReport", "hana", "report-reused-3")
    add("evt-july-dev-view-2", date(2026, 7, 7), 12, 0, "ViewReport", "dev", "report-reused-3")
    for index in range(4):
        add(f"evt-june-create-{index}", date(2026, 6, 8), 8, index, "CreateReport", "hana", "report-old-used")
    add("evt-october-create", date(2026, 10, 8), 8, 0, "CreateReport", "ada", "report-certified")
    add("evt-download-age-91", date(2026, 12, 10), 11, 0, "DownloadReport", "ada", "report-age-91")
    add("evt-export-age-90", date(2026, 11, 20), 14, 0, "ExportReport", "priya", "report-age-90")
    add("evt-analyze-report", date(2026, 12, 8), 10, 15, "AnalyzeInExcelReport", "lina", "report-old-used")
    add("evt-print-late", date(2026, 10, 16), 9, 0, "PrintReport", "priya", "report-late-use")
    add("evt-old-recent-view", date(2026, 12, 14), 16, 0, "ViewReport", "ada", "report-old-used")
    add("evt-tied-a-last", date(2026, 5, 4), 18, 0, "ViewReport", "cora", "report-tied-a")
    add("evt-tied-b-last", date(2026, 7, 1), 18, 0, "ViewReport", "ben", "report-tied-b")
    add("evt-bg15-october", date(2026, 10, 10), 10, 0, "ViewReport", "hana", "report-bg-15")
    add("evt-bg17-november", date(2026, 11, 10), 10, 0, "ViewReport", "dev", "report-bg-17")
    add("evt-bg19-december", date(2026, 12, 12), 10, 0, "ExportReport", "cora", "report-bg-19")
    for index, day in enumerate((date(2026, 10, 2), date(2026, 11, 6), date(2026, 12, 4), date(2026, 12, 11))):
        add(f"evt-edit-unused-{index}", day, 8, 10 + index, "EditReport", "hana", "report-bg-03")
    add("evt-share-unused", date(2026, 12, 3), 9, 0, "ShareReport", "ellie", "report-bg-03")
    add("evt-admin-scan", date(2026, 12, 5), 7, 0, "GetReportsAsAdmin", "ellie", "report-bg-03")
    add("evt-publish-web", date(2026, 12, 6), 7, 30, "PublishToWebReport", "ellie", "report-bg-14")
    add("evt-unclassified-external", date(2026, 12, 7), 13, 0, "AnalyzedByExternalApplication", "owen", "report-plain")
    model_events = [
        ("evt-refresh-unused-1", date(2026, 12, 1), 6, 0, "RefreshDataset", "svc-refresh", "model-bg-03"),
        ("evt-refresh-unused-2", date(2026, 12, 8), 6, 0, "RefreshDataset", "svc-refresh", "model-bg-03"),
        ("evt-refresh-unused-3", date(2026, 12, 15), 6, 0, "RefreshDataset", "svc-refresh", "model-bg-03"),
        ("evt-analyze-model", date(2026, 12, 9), 15, 0, "AnalyzeInExcelDataset", "lina", "model-bg-05"),
        ("evt-update-model", date(2026, 12, 2), 11, 0, "UpdateDataset", "hana", "model-bg-03"),
    ]
    for identifier, day, hour, minute, activity, user_key, model_key in model_events:
        model = found["models"][model_key]
        if parse_day(model["created"]) > day:
            continue
        workspace = found["workspaces"][model["workspace"]]
        user = found["people"].get(user_key) or next(row for row in world["services"] if row["key"] == user_key)
        rows.append(
            _event(
                identifier,
                f"{day.isoformat()}T{hour:02d}:{minute:02d}:00",
                activity,
                user["email"],
                workspace["id"],
                "",
                model["id"],
            )
        )
    add("evt-duplicate-a", date(2026, 6, 16), 13, 0, "ViewReport", "ellie", "report-certified")
    rows.append(dict(rows[-1]))
    add("evt-late-arrival", date(2026, 11, 2), 16, 0, "ViewReport", "ellie", "report-certified")
    late = dict(rows[-1])
    late_copy = dict(late)
    rows.append(late_copy)
    rows[-1]["CreationTime"] = "2026-11-02T16:00:00"
    # The duplicate row is delivered again on the December extract. CreationTime stays in November.
    delivered = dict(late)
    delivered["CreationTime"] = late["CreationTime"]
    delivered["_delivery_day"] = "2026-12-01"
    rows.append(delivered)
    for row in rows:
        row.setdefault("_delivery_day", row["CreationTime"][:10])
    return rows


def _viewers(world: dict, day: date) -> list[dict]:
    chosen = []
    inactive = set()
    if day.month == 6:
        inactive.update({"farah", "giles", "owen"})
    elif day.month == 8:
        inactive.update({"farah", "lina", "priya"})
    elif day.month == 9:
        inactive.update({"giles"})
    for person in world["people"]:
        if person["key"] == "mina" or person["key"] in inactive:
            continue
        until = person.get("enabled_until")
        if until and day > parse_day(until):
            continue
        chosen.append(person)
    return chosen


def _candidates(world: dict, day: date, month: int) -> list[tuple[dict, dict, dict]]:
    found = _lookup(world)
    rows = []
    for report in world["reports"]:
        if not report["fill"]:
            continue
        if parse_day(report["created"]) > day:
            continue
        if day < first_observable(report["created"]):
            continue
        deleted_on = report.get("deleted_on")
        if deleted_on and day >= parse_day(deleted_on):
            continue
        workspace = found["workspaces"][report["workspace"]]
        if workspace_state(workspace, day) == "Deleted":
            continue
        model_key = _binding(report, day)
        if parse_day(found["models"][model_key]["created"]) > day:
            continue
        if month == 4 and workspace["key"] == "ws-operations-sandbox":
            continue
        if month == 5 and report["key"] in {"report-tied-a", "report-tied-b"}:
            continue
        if month == 7 and workspace["key"] == "ws-commercial-dev":
            continue
        weight = 40 if month == 7 and report["key"] == "report-concentrated" else 1
        model = found["models"][_binding(report, day)]
        rows.append((weight, report, workspace, model))
    return rows


def _choose(rng: random.Random, weighted):
    total = sum(item[0] for item in weighted)
    pick = rng.randrange(total)
    cursor = 0
    for weight, report, workspace, model in weighted:
        cursor += weight
        if pick < cursor:
            return report, workspace, model
    return weighted[-1][1:]


def build_activity(world: dict, targets: dict[str, int], seed: int) -> dict[str, list[dict]]:
    rng = random.Random(seed)
    by_day: dict[str, list[dict]] = {day.isoformat(): [] for day in each_day()}
    for event in explicit_events(world):
        delivery = event["_delivery_day"]
        payload = {key: value for key, value in event.items() if not key.startswith("_")}
        by_day[delivery].append(payload)
    explicit_counts = {}
    for day_key, events in by_day.items():
        month_key = day_key[:7]
        explicit_counts[month_key] = explicit_counts.get(month_key, 0) + len(events)
    for month_start, month_end, month_key in _month_spans():
        target = targets[month_key]
        remaining = target - explicit_counts.get(month_key, 0)
        if remaining < 0:
            raise RuntimeError(f"{month_key} explicit events exceed the target")
        days = [day for day in each_day(month_start, month_end) if day <= END]
        base, extra = divmod(remaining, len(days))
        for index, day in enumerate(days):
            count = base + (1 if index < extra else 0)
            weighted = _candidates(world, day, day.month)
            viewers = _viewers(world, day)
            for sequence in range(count):
                report, workspace, model = _choose(rng, weighted)
                user = viewers[rng.randrange(len(viewers))]
                identifier = f"evt-{day.strftime('%Y%m%d')}-{sequence:05d}"
                minute = sequence % 60
                hour = 8 + (sequence // 60) % 10
                by_day[day.isoformat()].append(
                    _event(identifier, f"{day.isoformat()}T{hour:02d}:{minute:02d}:00", "ViewReport", user["email"], workspace["id"], report["id"], model["id"])
                )
    for events in by_day.values():
        events.sort(key=lambda row: (row["CreationTime"], row["Id"], row["ReportId"]))
    return by_day


def pages_for(events: list[dict], day: str, page_size: int) -> dict:
    chunks = [events[index : index + page_size] for index in range(0, len(events), page_size)] or [[]]
    pages = []
    for index, chunk in enumerate(chunks):
        last = index == len(chunks) - 1
        token = None if last else f"page-{index + 2}"
        uri = None
        if token:
            uri = (
                "https://api.powerbi.com/v1.0/myorg/admin/activityevents"
                f"?startDateTime='{day}T00:00:00Z'&endDateTime='{day}T23:59:59Z'&continuationToken={token}"
            )
        pages.append(
            {
                "activityEventEntities": chunk,
                "continuationToken": token,
                "continuationUri": uri,
                "lastResultSet": last,
            }
        )
    return {"pages": pages}


def _month_spans():
    spans = []
    for month, last in ((4, 30), (5, 31), (6, 30), (7, 31), (8, 31), (9, 30), (10, 31), (11, 30), (12, 15)):
        spans.append((date(2026, month, 1), date(2026, month, last), f"2026-{month:02d}"))
    return spans
