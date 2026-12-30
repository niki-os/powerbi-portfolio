"""Historical observation helpers."""

from __future__ import annotations


def available_at(observation: dict) -> str | None:
    return (observation.get("timing") or {}).get("evidence_availability_time")


def acquired_at(observation: dict) -> str | None:
    timing = observation.get("timing") or {}
    return timing.get("acquisition_completion_time") or timing.get("evidence_availability_time")


def completeness_of(observation: dict) -> str:
    return (observation.get("outcome") or {}).get("completeness") or "unknown"


def envelope(observation: dict, run_id: str, lineage_id: str) -> dict:
    return {
        "tenant_id": observation.get("tenant_id") or "kinfield-fictional",
        "source_observation_id": observation["observation_id"],
        "evidence_availability_at": available_at(observation),
        "acquired_at": acquired_at(observation),
        "completeness_status": completeness_of(observation),
        "lineage_id": lineage_id,
        "transformation_run_id": run_id,
    }


def latest_by(rows: list[dict], key_fields: tuple[str, ...], cutoff: str | None = None) -> list[dict]:
    selected = {}
    for row in rows:
        available = row.get("evidence_availability_at")
        if cutoff and available and available > cutoff:
            continue
        key = tuple(row.get(field) for field in key_fields)
        previous = selected.get(key)
        if previous is None or (available or "") >= (previous.get("evidence_availability_at") or ""):
            selected[key] = row
    return list(selected.values())
