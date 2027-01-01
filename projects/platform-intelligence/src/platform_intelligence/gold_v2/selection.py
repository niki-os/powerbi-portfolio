"""Historical evidence selection. Business validity and evidence eligibility are separate."""

from __future__ import annotations

from datetime import date, datetime

from platform_intelligence.gold_v2.timeutil import REPLAY_PERSISTED_DAY, parse_date, parse_timestamp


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


def latest_as_of(
    rows: list[dict],
    temporal_by_obs: dict[str, dict],
    identity_field: str,
    assessment: date,
    cutoff: str,
    prefer_source: str | None = None,
) -> dict[str, dict]:
    eligible: dict[str, list[tuple[str, int, dict]]] = {}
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
        preference = 1 if prefer_source and (row.get("source_id") == prefer_source or (temporal or {}).get("source_id") == prefer_source) else 0
        eligible.setdefault(identity, []).append((stamp, preference, dict(row)))
    selected = {}
    for identity, candidates in eligible.items():
        ordered = sorted(candidates, key=lambda item: (item[0], item[1], str(item[2].get("source_observation_id") or "")), reverse=True)
        merged = dict(ordered[0][2])
        for _stamp, _preference, row in ordered[1:]:
            for key, value in row.items():
                if merged.get(key) in {None, ""} and value not in {None, ""}:
                    merged[key] = value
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
