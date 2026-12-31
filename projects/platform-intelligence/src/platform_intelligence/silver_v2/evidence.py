"""Bronze evidence selection through BronzeEvidenceReader."""

from __future__ import annotations

import json
from pathlib import Path

from platform_intelligence.bronze_reader_v2 import BronzeEvidenceReader


class EvidenceError(RuntimeError):
    pass


DE06B_SOURCES = {
    "powerbi.workspace_scanner",
    "fabric.admin_workspaces",
    "fabric.items",
    "fabric.admin_items",
    "powerbi.capacities",
    "powerbi.admin_reports",
    "powerbi.admin_datasets",
    "powerbi.workspace_access",
    "graph.users",
    "graph.groups",
    "graph.service_principals",
    "graph.group_members",
    "graph.group_transitive_members",
    "supplementary.item_permissions",
}

DEFINITION_SOURCES = {
    "fabric.report_definition",
    "fabric.semantic_model_definition",
}

OPERATIONAL_SOURCES = {
    "powerbi.activity_events",
    "powerbi.refresh_history",
    "powerbi.refreshables",
    "powerbi.gateways",
    "graph.user_license_assignments",
    "graph.subscribed_skus",
    "graph.license_details",
    "fabric.tenant_settings",
    "telemetry.capacity_overview_events",
    "supplementary.adoption_targets",
    "supplementary.approved_external_admins",
    "supplementary.capacity_expenditure",
    "supplementary.capacity_performance",
    "supplementary.content_lifecycle",
    "supplementary.employment_status",
    "supplementary.freshness_requirements",
    "supplementary.gateway_architecture",
    "supplementary.gateway_availability",
    "supplementary.gateway_inventory",
    "supplementary.governance_exceptions",
    "supplementary.governance_policy",
    "supplementary.incidents",
    "supplementary.license_expenditure",
    "supplementary.ownership_registry",
    "supplementary.workload_requirements",
}

PAYLOAD_SOURCES = DE06B_SOURCES | DEFINITION_SOURCES | OPERATIONAL_SOURCES


def select_evidence(runtime_root: Path, cutoff: str | None) -> dict:
    reader = BronzeEvidenceReader(runtime_root)
    integrity = reader.verify()
    if not integrity.get("ok"):
        raise EvidenceError("Bronze integrity verification failed.")
    observations = reader.enumerate(cutoff=cutoff) if cutoff else reader.enumerate()
    selected = []
    payloads_read = 0
    unique_payloads = set()
    cache: dict[str, object] = {}
    for observation in observations:
        available = (observation.get("timing") or {}).get("evidence_availability_time")
        if cutoff and available and available > cutoff:
            continue
        if observation.get("source_id") not in PAYLOAD_SOURCES and observation.get("source_id"):
            selected.append({"observation": observation, "payload": None})
            continue
        payload = None
        payload_id = (observation.get("response") or {}).get("payload_id")
        completeness = (observation.get("outcome") or {}).get("completeness")
        if payload_id and completeness in {"complete", "partial"}:
            if payload_id not in cache:
                body = reader.get_payload(observation["observation_id"])
                payloads_read += 1
                unique_payloads.add(payload_id)
                try:
                    cache[payload_id] = json.loads(body.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    cache[payload_id] = None
            payload = cache[payload_id]
        selected.append({"observation": observation, "payload": payload})
    return {
        "reader": reader,
        "integrity": integrity,
        "observations": selected,
        "payloads_read": payloads_read,
        "unique_payloads": len(unique_payloads),
        "parsed_reuse": max(0, payloads_read - len(unique_payloads)),
    }
