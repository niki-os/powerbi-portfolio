"""DE-06F finalization: temporal evidence and legacy compatibility map."""

from __future__ import annotations

from platform_intelligence.silver_v2 import TIMING_VERSION
from platform_intelligence.silver_v2.compat import compat_rows
from platform_intelligence.silver_v2.history import acquired_at, available_at
from platform_intelligence.silver_v2.identity import observation_key

DE06F_TABLES = [
    "incident_observation",
    "legacy_silver_compat_map",
    "license_service_plan",
    "observation_temporal_evidence",
    "principal_service_plan_observation",
]


def apply_finalization(builder) -> None:
    _temporal_evidence(builder)
    for row in compat_rows():
        builder.add("legacy_silver_compat_map", row, (row["compat_map_id"],))


def _temporal_evidence(builder) -> None:
    for item in builder.selected:
        observation = item["observation"]
        timing = observation.get("timing") or {}
        observation_id = observation["observation_id"]
        lineage_id = builder.lineage_for(observation)
        temporal_id = observation_key("temporal", observation_id)
        builder.add(
            "observation_temporal_evidence",
            {
                "temporal_evidence_id": temporal_id,
                "source_id": observation.get("source_id"),
                "source_observation_time": timing.get("source_observation_time"),
                "source_modified_at": timing.get("source_modified_time") or timing.get("source_modified_at"),
                "snapshot_time": timing.get("snapshot_time"),
                "effective_start_at": timing.get("effective_start_at"),
                "effective_end_at": timing.get("effective_end_at"),
                "event_at": timing.get("event_time") or timing.get("event_at"),
                "interval_start_at": timing.get("interval_start_at"),
                "interval_end_at": timing.get("interval_end_at"),
                "timing_version": TIMING_VERSION,
                "authoritative": True,
                "tenant_id": observation.get("tenant_id") or builder.context.tenant_id,
                "source_observation_id": observation_id,
                "evidence_availability_at": available_at(observation),
                "acquired_at": acquired_at(observation),
                "completeness_status": (observation.get("outcome") or {}).get("completeness") or "unknown",
                "lineage_id": lineage_id,
                "transformation_run_id": builder.context.run_id,
            },
            (temporal_id,),
        )
