"""Central activity-operation classification and consumption attribution.

Unused-content and inactivity diagnostics share this module. Usage & Adoption
KPIs keep their approved ViewReport contracts until a later review.
"""

from __future__ import annotations

import json
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

from platform_intelligence.gold.kpis import Silver, _date, _day_available, _event_available


PROJECT = Path(__file__).resolve().parents[3]
CLASSIFICATION_PATH = PROJECT / "config" / "activity-operations.json"

INACTIVITY_CLASSIFICATIONS = [
    {"inactivity_classification_key": "le_30", "inactivity_classification": "≤30 days", "inactivity_classification_sort": 1, "assignment": "exact", "min_days": 0, "max_days": 30},
    {"inactivity_classification_key": "d31_60", "inactivity_classification": "31–60 days", "inactivity_classification_sort": 2, "assignment": "exact", "min_days": 31, "max_days": 60},
    {"inactivity_classification_key": "d61_90", "inactivity_classification": "61–90 days", "inactivity_classification_sort": 3, "assignment": "exact", "min_days": 61, "max_days": 90},
    {"inactivity_classification_key": "d91_180", "inactivity_classification": "91–180 days", "inactivity_classification_sort": 4, "assignment": "exact", "min_days": 91, "max_days": 180},
    {"inactivity_classification_key": "d181_365", "inactivity_classification": "181–365 days", "inactivity_classification_sort": 5, "assignment": "exact", "min_days": 181, "max_days": 365},
    {"inactivity_classification_key": "gt_365", "inactivity_classification": ">365 days", "inactivity_classification_sort": 6, "assignment": "exact", "min_days": 366, "max_days": None},
    {"inactivity_classification_key": "at_least_90", "inactivity_classification": "At least 90 days", "inactivity_classification_sort": 7, "assignment": "bounded", "min_days": 90, "max_days": 179},
    {"inactivity_classification_key": "at_least_180", "inactivity_classification": "At least 180 days", "inactivity_classification_sort": 8, "assignment": "bounded", "min_days": 180, "max_days": 365},
    {"inactivity_classification_key": "unknown", "inactivity_classification": "Unknown", "inactivity_classification_sort": 9, "assignment": "unknown", "min_days": None, "max_days": None},
]


@lru_cache(maxsize=1)
def load_classification() -> dict:
    return json.loads(CLASSIFICATION_PATH.read_text(encoding="utf-8"))


def classify_operation(operation: str | None) -> dict:
    catalog = load_classification()
    if not operation:
        return {
            "operation": operation,
            "category": catalog["default_category"],
            "item_attribution": "none",
            "rationale": "Missing operation identifier.",
        }
    row = catalog["operations"].get(operation)
    if not row:
        return {
            "operation": operation,
            "category": catalog["default_category"],
            "item_attribution": "none",
            "rationale": "Operation is not in the versioned classification mapping.",
        }
    return {"operation": operation, **row}


def is_consumption(operation: str | None) -> bool:
    return classify_operation(operation)["category"] == "consumption"


def is_maintenance(operation: str | None) -> bool:
    return classify_operation(operation)["category"] in {
        "maintenance_and_upkeep",
        "creation_and_authoring",
        "administration_and_governance",
    }


def classification_rows() -> list[dict]:
    catalog = load_classification()
    rows = []
    for operation, spec in sorted(catalog["operations"].items()):
        rows.append(
            {
                "classification_version": catalog["classification_version"],
                "operation": operation,
                "display_name": spec.get("display_name"),
                "category": spec["category"],
                "item_attribution": spec.get("item_attribution"),
                "rationale": spec.get("rationale"),
                "limitations": spec.get("limitations"),
            }
        )
    return rows


def _binding_history(silver: Silver, assessment: date) -> dict[str, list[dict]]:
    history: dict[str, list[dict]] = {}
    for report in silver.reports:
        if report.get("snapshot_date") and report["snapshot_date"] <= assessment.isoformat():
            history.setdefault(report["report_id"], []).append(report)
    for report_id, rows in history.items():
        history[report_id] = sorted(rows, key=lambda row: row["snapshot_date"])
    return history


def bound_model(history: dict[str, list[dict]], report_id: str | None, event_day: date | None, assessment: date) -> str | None:
    rows = history.get(report_id or "", [])
    cutoff = (event_day or assessment).isoformat()
    latest = None
    for row in rows:
        if row["snapshot_date"] <= cutoff:
            latest = row
        else:
            break
    return None if not latest else latest.get("dataset_id")


def _available_events(silver: Silver, assessment: date, config: dict) -> list[dict]:
    seen = set()
    rows = []
    for event in silver.activity:
        event_id = event.get("event_id")
        if event_id in seen:
            continue
        when = _date(event.get("creation_time"))
        if not when or when > assessment or not _event_available(silver, event, config):
            continue
        seen.add(event_id)
        rows.append(event)
    return rows


def attribute_event(event: dict, history: dict[str, list[dict]], assessment: date) -> list[dict]:
    spec = classify_operation(event.get("operation"))
    if spec["category"] != "consumption":
        return []
    method = spec.get("item_attribution") or "none"
    event_day = _date(event.get("creation_time"))
    report_id = event.get("report_id") or None
    dataset_id = event.get("dataset_id") or None
    attributions = []

    def add(item_id: str | None, item_type: str, attribution_method: str) -> None:
        if not item_id:
            return
        attributions.append(
            {
                "event_id": event.get("event_id"),
                "creation_time": event.get("creation_time"),
                "operation": event.get("operation"),
                "item_id": item_id,
                "item_type": item_type,
                "attribution_method": attribution_method,
                "report_id": report_id,
                "dataset_id": dataset_id,
            }
        )

    if method == "dashboard_only":
        return []
    if method == "model_only":
        add(dataset_id, "semantic_model", "direct_semantic_model")
        return attributions
    if method == "contextual_report_or_model":
        if report_id:
            add(report_id, "report", "direct_report")
            bound = bound_model(history, report_id, event_day, assessment)
            add(bound, "semantic_model", "historical_report_binding")
            return attributions
        add(dataset_id, "semantic_model", "direct_semantic_model")
        return attributions
    if method == "report_and_bound_model":
        add(report_id, "report", "direct_report")
        bound = bound_model(history, report_id, event_day, assessment)
        if bound:
            add(bound, "semantic_model", "historical_report_binding")
        elif dataset_id:
            add(dataset_id, "semantic_model", "event_dataset_id")
        return attributions
    return attributions


def attributed_consumption(silver: Silver, assessment: date, config: dict) -> list[dict]:
    history = _binding_history(silver, assessment)
    rows = []
    seen = set()
    for event in _available_events(silver, assessment, config):
        for row in attribute_event(event, history, assessment):
            key = (row["event_id"], row["item_id"], row["attribution_method"])
            if key in seen:
                continue
            seen.add(key)
            rows.append(row)
    return rows


def consumption_index(attributions: list[dict]) -> dict[str, list[dict]]:
    index: dict[str, list[dict]] = {}
    for row in attributions:
        index.setdefault(row["item_id"], []).append(row)
    for item_id, rows in index.items():
        index[item_id] = sorted(rows, key=lambda row: (row.get("creation_time") or "", row.get("event_id") or ""))
    return index


def window_consumed_items(attributions: list[dict], start: date, end: date) -> tuple[set[str], set[str]]:
    reports = set()
    models = set()
    for row in attributions:
        when = _date(row.get("creation_time"))
        if not when or when < start or when > end:
            continue
        if row["item_type"] == "report":
            reports.add(row["item_id"])
        elif row["item_type"] == "semantic_model":
            models.add(row["item_id"])
    return reports, models


def last_maintenance(silver: Silver, item_id: str, assessment: date, config: dict) -> str | None:
    latest = None
    for event in _available_events(silver, assessment, config):
        if not is_maintenance(event.get("operation")):
            continue
        if event.get("report_id") != item_id and event.get("dataset_id") != item_id:
            continue
        when = event.get("creation_time")
        if when and (latest is None or when > latest):
            latest = when
    return latest


def _coverage_complete(silver: Silver, start: date, end: date, config: dict) -> bool:
    if start > end:
        return True
    cursor = start
    while cursor <= end:
        if not _day_available(silver, cursor, config):
            return False
        cursor += timedelta(days=1)
    return True


def _trailing_start(silver: Silver, assessment: date, config: dict, floor: date | None) -> date | None:
    cursor = assessment
    start = None
    while True:
        if floor and cursor < floor:
            break
        if not _day_available(silver, cursor, config):
            break
        start = cursor
        cursor -= timedelta(days=1)
        if cursor < date(2020, 1, 1):
            break
    return start


def exact_bucket(age_days: int | None) -> dict:
    if age_days is None or age_days < 0:
        return INACTIVITY_CLASSIFICATIONS[-1]
    for bucket in INACTIVITY_CLASSIFICATIONS:
        if bucket["assignment"] != "exact":
            continue
        if bucket["max_days"] is None and age_days >= bucket["min_days"]:
            return bucket
        if bucket["max_days"] is not None and bucket["min_days"] <= age_days <= bucket["max_days"]:
            return bucket
    return INACTIVITY_CLASSIFICATIONS[-1]


def bounded_bucket(minimum_days: int | None) -> dict:
    if minimum_days is None or minimum_days < 0:
        return INACTIVITY_CLASSIFICATIONS[-1]
    if minimum_days >= 366:
        return exact_bucket(minimum_days)
    if minimum_days >= 180:
        return next(row for row in INACTIVITY_CLASSIFICATIONS if row["inactivity_classification_key"] == "at_least_180")
    if minimum_days >= 90:
        return next(row for row in INACTIVITY_CLASSIFICATIONS if row["inactivity_classification_key"] == "at_least_90")
    return INACTIVITY_CLASSIFICATIONS[-1]


def inactivity_for_item(
    *,
    silver: Silver,
    config: dict,
    assessment: date,
    item_id: str,
    created_day: date | None,
    attributions: list[dict],
) -> dict:
    events = attributions or []
    last = events[-1] if events else None
    last_at = None if not last else last.get("creation_time")
    last_day = _date(last_at)
    last_operation = None if not last else last.get("operation")
    last_method = None if not last else last.get("attribution_method")
    lifetime_start = created_day
    lifetime_complete = bool(created_day and _coverage_complete(silver, created_day, assessment, config))
    trailing = _trailing_start(silver, assessment, config, created_day)
    if lifetime_complete:
        observation = "complete_lifetime"
    elif trailing:
        observation = "trailing_complete"
    elif _day_available(silver, assessment, config):
        observation = "incomplete"
    else:
        observation = "missing"

    exact_days = None
    minimum_days = None
    never_consumed = False
    evidence = "unknown"
    if last_day and _coverage_complete(silver, last_day, assessment, config):
        exact_days = (assessment - last_day).days
        evidence = "exact"
    elif not events and lifetime_complete:
        exact_days = (assessment - created_day).days
        never_consumed = True
        evidence = "never_consumed"
    else:
        if trailing:
            trailing_events = [row for row in events if _date(row.get("creation_time")) and _date(row.get("creation_time")) >= trailing]
            if not trailing_events:
                day_before = trailing - timedelta(days=1)
                minimum_days = (assessment - day_before).days
                evidence = "bounded"
            elif last_day and last_day >= trailing and not _coverage_complete(silver, last_day, assessment, config):
                evidence = "insufficient_evidence"
            else:
                evidence = "insufficient_evidence"
        else:
            evidence = "insufficient_evidence" if events or created_day else "unknown"

    if evidence in {"exact", "never_consumed"}:
        bucket = exact_bucket(exact_days)
        minimum_days = exact_days
    elif evidence == "bounded":
        bucket = bounded_bucket(minimum_days)
        if bucket["assignment"] == "exact":
            evidence = "bounded"
    else:
        bucket = INACTIVITY_CLASSIFICATIONS[-1]

    return {
        "last_qualifying_consumption_at": last_at,
        "last_qualifying_consumption_operation": last_operation,
        "consumption_attribution_method": last_method,
        "exact_inactivity_age_days": exact_days if evidence in {"exact", "never_consumed"} else None,
        "minimum_confirmed_inactivity_age_days": minimum_days,
        "inactivity_classification_key": bucket["inactivity_classification_key"],
        "inactivity_classification": bucket["inactivity_classification"],
        "inactivity_classification_sort": bucket["inactivity_classification_sort"],
        "inactivity_evidence_classification": evidence,
        "never_consumed": never_consumed,
        "consumption_observation_coverage": observation,
        "lifetime_evidence_complete": lifetime_complete,
        "lifetime_start": None if not lifetime_start else lifetime_start.isoformat(),
    }
