"""Historical evidence selection. Business validity and evidence eligibility are separate."""

from __future__ import annotations

import json
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path

from platform_intelligence.gold_v2.timeutil import REPLAY_PERSISTED_DAY, parse_date

COMPLETE_STATUSES = {"complete", "complete_empty"}
PARTIAL_STATUSES = {"partial", "incomplete", "truncated"}
UNAVAILABLE_STATUSES = {"missing", "unauthorized", "failed", "unknown", "unavailable", "pending"}
PREFERRED_ACCESS_SOURCE = "powerbi.workspace_access"
FALLBACK_ACCESS_SOURCE = "powerbi.workspace_scanner"


def _norm(value) -> str | None:
    if value is None or value == "":
        return None
    return str(value).replace("+00:00", "Z").replace(" ", "T")


def evidence_eligible(available, observed, cutoff: str | None) -> bool:
    """Return whether evidence was available at the assessment cutoff.

    Historical replay persists many observations at 2026-12-16. Those rows remain
    historically eligible when the source observation time is missing or not after
    the cutoff. A later availability stamp that is not replay persistence is excluded.
    """
    if not cutoff:
        return True
    available_text = _norm(available)
    observed_text = _norm(observed)
    cutoff_text = _norm(cutoff) or cutoff
    replay_persisted = bool(available_text and available_text.startswith(REPLAY_PERSISTED_DAY))
    if replay_persisted:
        if observed_text and observed_text > cutoff_text and observed_text[:10] > cutoff_text[:10]:
            return False
        if observed_text and observed_text[:10] > cutoff_text[:10]:
            return False
        return True
    if available_text and available_text > cutoff_text:
        return False
    return True


def observation_time(row: dict, temporal: dict | None) -> str | None:
    if temporal:
        return temporal.get("source_observation_time") or temporal.get("snapshot_time") or temporal.get("event_at")
    return row.get("source_observation_time") or row.get("snapshot_time") or row.get("event_at")


def business_valid_on(observation_at, assessment: date) -> bool:
    observed = parse_date(observation_at)
    if observed is None:
        return True
    return observed <= assessment


def effective_on(start, end, assessment: date) -> bool:
    start_day = parse_date(start)
    end_day = parse_date(end)
    if start_day and start_day > assessment:
        return False
    if end_day and assessment > end_day:
        return False
    return True


def event_in_period(event_at, assessment: date, period_start: date | None = None) -> bool:
    when = parse_date(event_at)
    if when is None:
        return False
    if when > assessment:
        return False
    if period_start and when < period_start:
        return False
    return True


def _completeness(row: dict, temporal: dict | None) -> str:
    return str(row.get("completeness_status") or (temporal or {}).get("completeness_status") or "unknown")


def _source_id(row: dict, temporal: dict | None) -> str | None:
    return row.get("source_id") or (temporal or {}).get("source_id")


def _attribute_record(
    value,
    source_row: dict | None,
    temporal: dict | None,
    reason: str,
    carried_forward: bool,
    confirmation: str,
) -> dict:
    return {
        "value": value,
        "source_observation_id": None if source_row is None else source_row.get("source_observation_id"),
        "source_authority": None if source_row is None else _source_id(source_row, temporal),
        "source_observation_time": None if source_row is None else observation_time(source_row, temporal),
        "evidence_availability_at": None if source_row is None else source_row.get("evidence_availability_at") or (temporal or {}).get("evidence_availability_at"),
        "selection_reason": reason,
        "carried_forward": carried_forward,
        "confirmation_status": confirmation,
    }


@lru_cache(maxsize=1)
def load_attribute_selection_contract() -> dict:
    path = Path(__file__).resolve().parents[3] / "config" / "contracts" / "gold" / "historical-attribute-selection.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _source_expresses(source_id: str | None, observation_table: str | None, field: str, contract: dict | None) -> bool:
    if not source_id or not observation_table:
        return True
    tables = (contract or {}).get("observation_tables") or {}
    source_map = tables.get(observation_table) or {}
    if source_id not in source_map:
        return True
    return field in set(source_map.get(source_id) or [])


def _source_preference(source_id: str | None, observation_table: str | None, field: str, prefer_source: str | None, contract: dict | None) -> int:
    preferred = ((contract or {}).get("preferred_sources") or {}).get(f"{observation_table}.{field}")
    if preferred and source_id in preferred:
        return len(preferred) - preferred.index(source_id)
    table_preferred = ((contract or {}).get("preferred_sources") or {}).get(observation_table or "")
    if table_preferred and source_id in table_preferred:
        return len(table_preferred) - table_preferred.index(source_id)
    if prefer_source and source_id == prefer_source:
        return 1
    return 0


def select_attributes(
    ordered: list[tuple[str, int, dict, dict | None]],
    attribute_fields: tuple[str, ...] | None = None,
    observation_table: str | None = None,
    prefer_source: str | None = None,
    contract: dict | None = None,
) -> tuple[dict, dict]:
    """Select as-of attributes using source expression and observation completeness.

    A later complete observation with a null attribute does not reuse an older value
    when that source expresses the attribute. A source that omits an attribute cannot
    clear a previously observed value. A later partial observation may retain a
    previously observed non-null value as last-known evidence.
    """
    latest_stamp, _preference, latest, latest_temporal = ordered[0]
    merged = dict(latest)
    fields = attribute_fields or tuple(
        key
        for key in latest
        if key
        not in {
            "source_observation_id",
            "evidence_availability_at",
            "completeness_status",
            "lineage_id",
            "transformation_run_id",
            "tenant_id",
            "acquired_at",
            "source_id",
        }
    )
    provenance = {}
    latest_completeness = _completeness(latest, latest_temporal)
    selection_contract = contract if contract is not None else load_attribute_selection_contract()
    for field in fields:
        relevant = []
        for stamp, _preference, row, temporal in ordered:
            source_id = _source_id(row, temporal)
            value = row.get(field)
            expresses = _source_expresses(source_id, observation_table, field, selection_contract)
            if value not in {None, ""} or value == "" or expresses:
                relevant.append(
                    (
                        stamp,
                        _source_preference(source_id, observation_table, field, prefer_source, selection_contract),
                        row,
                        temporal,
                        expresses,
                    )
                )
        if not relevant:
            merged[field] = None
            provenance[field] = _attribute_record(None, latest, latest_temporal, "unknown_or_unavailable", False, "unknown")
            continue
        relevant.sort(key=lambda item: (item[0], item[1], str(item[2].get("source_observation_id") or "")), reverse=True)
        chosen_stamp, _pref, chosen, chosen_temporal, expresses = relevant[0]
        chosen_value = chosen.get(field)
        chosen_completeness = _completeness(chosen, chosen_temporal)
        if chosen_value not in {None, ""}:
            merged[field] = chosen_value
            carried = chosen_stamp < latest_stamp
            provenance[field] = _attribute_record(
                chosen_value,
                chosen,
                chosen_temporal,
                "source_omission_last_known" if carried else "latest_observed_value",
                carried,
                "last_known" if carried or chosen_completeness not in COMPLETE_STATUSES else "confirmed",
            )
            continue
        if chosen_value == "":
            merged[field] = ""
            provenance[field] = _attribute_record(
                "",
                chosen,
                chosen_temporal,
                "explicitly_cleared",
                False,
                "confirmed" if chosen_completeness in COMPLETE_STATUSES else "last_known",
            )
            continue
        if chosen_completeness in COMPLETE_STATUSES and expresses:
            merged[field] = None
            provenance[field] = _attribute_record(
                None,
                chosen,
                chosen_temporal,
                "complete_observation_null",
                False,
                "confirmed_null",
            )
            continue
        carried = None
        carried_temporal = None
        for _stamp, _pref, row, temporal, _expresses in relevant[1:]:
            if row.get(field) not in {None, ""} and _completeness(row, temporal) in COMPLETE_STATUSES | PARTIAL_STATUSES | {"unknown"}:
                carried = row
                carried_temporal = temporal
                break
        if carried is not None and chosen_completeness in PARTIAL_STATUSES:
            merged[field] = carried.get(field)
            provenance[field] = _attribute_record(
                carried.get(field),
                carried,
                carried_temporal,
                "partial_observation_last_known",
                True,
                "last_known",
            )
        else:
            merged[field] = None
            provenance[field] = _attribute_record(
                None,
                chosen,
                chosen_temporal,
                "unknown_or_unavailable",
                False,
                "unknown",
            )
        _ = chosen_stamp
    merged["_attribute_provenance"] = provenance
    merged["_selection_stamp"] = latest_stamp
    merged["_latest_completeness"] = latest_completeness
    return merged, provenance


def latest_as_of(
    rows: list[dict],
    temporal_by_obs: dict[str, dict],
    identity_field: str,
    assessment: date,
    cutoff: str,
    prefer_source: str | None = None,
    attribute_fields: tuple[str, ...] | None = None,
    observation_table: str | None = None,
) -> dict[str, dict]:
    eligible: dict[str, list[tuple[str, int, dict, dict | None]]] = {}
    for row in rows:
        identity = row.get(identity_field)
        if not identity:
            continue
        temporal = temporal_by_obs.get(row.get("source_observation_id") or "")
        observed = observation_time(row, temporal)
        available = row.get("evidence_availability_at") or (temporal or {}).get("evidence_availability_at")
        if not evidence_eligible(available, observed, cutoff):
            continue
        if not business_valid_on(observed, assessment):
            continue
        stamp = _norm(observed) or ""
        preference = 1 if prefer_source and _source_id(row, temporal) == prefer_source else 0
        eligible.setdefault(identity, []).append((stamp, preference, dict(row), temporal))
    selected = {}
    for identity, candidates in eligible.items():
        ordered = sorted(candidates, key=lambda item: (item[0], item[1], str(item[2].get("source_observation_id") or "")), reverse=True)
        merged, _provenance = select_attributes(
            ordered,
            attribute_fields,
            observation_table=observation_table,
            prefer_source=prefer_source,
        )
        selected[identity] = merged
    return selected


def eligible_rows(rows: list[dict], temporal_by_obs: dict[str, dict], cutoff: str, assessment: date | None = None) -> list[dict]:
    kept = []
    for row in rows:
        temporal = temporal_by_obs.get(row.get("source_observation_id") or "")
        observed = observation_time(row, temporal)
        available = row.get("evidence_availability_at") or (temporal or {}).get("evidence_availability_at")
        if not evidence_eligible(available, observed, cutoff):
            continue
        if assessment is not None and observed and not business_valid_on(observed, assessment):
            continue
        kept.append(row)
    return kept


def hours_between(later: datetime, earlier: datetime) -> float:
    return (later - earlier).total_seconds() / 3600.0


def observation_age_days(observed, assessment: date) -> int | None:
    observed_day = parse_date(observed)
    if observed_day is None:
        return None
    return (assessment - observed_day).days


def provenance_json(provenance: dict | None) -> str | None:
    if not provenance:
        return None
    return json.dumps(provenance, sort_keys=True, default=str)


def coverage_complete(coverage_by_day: dict[str, dict], start: date, end: date) -> bool:
    cursor = start
    while cursor <= end:
        row = coverage_by_day.get(cursor.isoformat())
        if not row or row.get("coverage_status") not in {"complete", "complete_empty", "recovered"}:
            return False
        cursor = date.fromordinal(cursor.toordinal() + 1)
    return True
