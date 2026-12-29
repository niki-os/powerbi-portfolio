"""Write the Kinfield fixture tree and generation manifest."""

from __future__ import annotations

import json
from pathlib import Path

from generation.activity import build_activity, pages_for
from generation.calendar import ACTIVITY_GAP, ASSESSMENTS, END, START, month_windows, snapshot_dates, split_around_gaps
from generation.financial import build_financial
from generation.governance import build_governance
from generation.inventory import build_snapshot
from generation.io_utils import dump
from generation.operations import build_capacity, build_gateway, build_incidents
from generation.population import build_population, eid
from generation.refresh import build_refreshes


def generate(project_root: Path, output_dir: Path | None = None) -> dict:
    project_root = project_root.resolve()
    output_dir = (output_dir or (project_root / "fixtures" / "kinfield")).resolve()
    settings = json.loads((project_root / "config" / "demonstration.json").read_text(encoding="utf-8"))
    world = build_population()
    output_dir.mkdir(parents=True, exist_ok=True)
    checksums = {}
    snapshots = snapshot_dates()
    for day in snapshots:
        snapshot = build_snapshot(world, day)
        stamp = day.isoformat()
        checksums[f"api/scanner/{stamp}.json"] = dump(output_dir / "api" / "scanner" / f"{stamp}.json", {key: snapshot[key] for key in ("modified", "result", "submit")})
        checksums[f"api/fabric-workspaces/{stamp}.json"] = dump(output_dir / "api" / "fabric-workspaces" / f"{stamp}.json", snapshot["fabric_workspaces"])
        checksums[f"api/items/{stamp}.json"] = dump(output_dir / "api" / "items" / f"{stamp}.json", snapshot["items"])
        checksums[f"api/access/{stamp}.json"] = dump(output_dir / "api" / "access" / f"{stamp}.json", snapshot["access"])
        checksums[f"api/users/{stamp}.json"] = dump(output_dir / "api" / "users" / f"{stamp}.json", snapshot["users"])
        checksums[f"api/capacities/{stamp}.json"] = dump(output_dir / "api" / "capacities" / f"{stamp}.json", snapshot["capacities"])
        checksums[f"api/gateways/{stamp}.json"] = dump(output_dir / "api" / "gateways" / f"{stamp}.json", snapshot["gateways"])
        checksums[f"api/subscribed-skus/{stamp}.json"] = dump(output_dir / "api" / "subscribed-skus" / f"{stamp}.json", snapshot["skus"])
    activity = build_activity(world, settings["activity_targets"], settings["seeds"]["activity"])
    activity_count = 0
    recovered_count = 0
    for day, events in activity.items():
        if day == ACTIVITY_GAP.isoformat():
            recovered_count = len(events)
            checksums[f"recovery/api/activity/{day}.json"] = dump(
                output_dir / "recovery" / "api" / "activity" / f"{day}.json",
                pages_for(events, day, settings["activity_page_size"]),
            )
            continue
        activity_count += len(events)
        checksums[f"api/activity/{day}.json"] = dump(
            output_dir / "api" / "activity" / f"{day}.json",
            pages_for(events, day, settings["activity_page_size"]),
        )
    refreshes = build_refreshes(world)
    refresh_count = sum(len(rows) for rows in refreshes.values())
    checksums["api/refreshes.json"] = dump(output_dir / "api" / "refreshes.json", refreshes)
    licenses = {}
    for person in world["people"]:
        details = []
        if person["licensed"]:
            details.append({"skuId": eid("sku-pro"), "skuPartNumber": "POWER_BI_PRO"})
        licenses[person["id"]] = {"value": details}
    checksums["api/licenses.json"] = dump(output_dir / "api" / "licenses.json", licenses)
    supplementary = build_governance(world, settings["policy"])
    supplementary["gateway_availability.json"] = _records("supplementary.gateway_availability", "supplementary_operational", build_gateway(world))
    supplementary["capacity_performance.json"] = _records("supplementary.capacity_performance", "supplementary_operational", build_capacity(world))
    supplementary["incidents.json"] = _records("supplementary.incidents", "supplementary_operational", build_incidents())
    supplementary.update(build_financial(world, settings["policy"]))
    for name, payload in supplementary.items():
        checksums[f"supplementary/{name}"] = dump(output_dir / "supplementary" / name, payload)
    coverage = _coverage(world, snapshots, activity_count, recovered_count, refresh_count, supplementary, settings)
    scenario_index = _scenario_index(world)
    checksums["coverage.json"] = dump(output_dir / "coverage.json", coverage)
    checksums["scenario-index.json"] = dump(output_dir / "scenario-index.json", scenario_index)
    manifest = {
        "activity_events": activity_count,
        "checksums": checksums,
        "config_version": settings["generator_version"],
        "evidence_end": END.isoformat(),
        "evidence_start": START.isoformat(),
        "generator_version": settings["generator_version"],
        "previous_generator_version": settings.get("previous_generator_version"),
        "recovered_activity_events": recovered_count,
        "refresh_attempts": refresh_count,
        "seeds": settings["seeds"],
        "snapshot_count": len(snapshots),
    }
    dump(output_dir / "generation-manifest.json", manifest)
    return manifest


def _records(source_id: str, classification: str, records: list[dict]) -> dict:
    return {"classification": classification, "contract": "original_demonstration", "records": records, "source_id": source_id}


def _coverage(world, snapshots, activity_count, recovered_count, refresh_count, supplementary, settings) -> dict:
    recovery = settings["recovery"]
    return {
        "activity_events": activity_count,
        "activity_gap_dates": [ACTIVITY_GAP.isoformat()],
        "assessment_dates": [day.isoformat() for day in ASSESSMENTS],
        "capacity_observations": len(supplementary["capacity_performance.json"]["records"]),
        "evidence_end": END.isoformat(),
        "evidence_start": START.isoformat(),
        "gateway_observations": len(supplementary["gateway_availability.json"]["records"]),
        "incidents": len(supplementary["incidents.json"]["records"]),
        "license_skipped_user_ids": [],
        "models": [{"id": row["id"], "key": row["key"], "mode": row["mode"], "workspace_id": eid(row["workspace"])} for row in world["models"]],
        "recovered_activity_events": recovered_count,
        "recovery": {
            "activity_gap_date": recovery["activity_gap_date"],
            "available_at": recovery["available_at"],
            "original_august_cutoff": recovery["original_august_cutoff"],
            "restated_august_cutoff": recovery["restated_august_cutoff"],
        },
        "refresh_attempts": refresh_count,
        "skipped_access": [{"date": "2026-08-31", "reason": "intentional missing access extract", "workspace_id": eid("ws-excess-access")}],
        "activity_windows": [[start.isoformat(), end.isoformat()] for start, end in _windows()],
        "snapshot_dates": [day.isoformat() for day in snapshots],
        "workspaces": [{"id": row["id"], "key": row["key"], "type": row["type"]} for row in world["workspaces"]],
    }


def _windows():
    gaps = {ACTIVITY_GAP}
    windows = []
    for start, end in month_windows():
        windows.extend(split_around_gaps(start, min(end, END), gaps))
    return windows


def _scenario_index(world: dict) -> dict:
    ids = {}
    for bucket in ("people", "services", "groups", "capacities", "gateways", "workspaces", "models", "reports"):
        for row in world[bucket]:
            ids[row["key"]] = row["id"]
    kpis = {
        "unused_content_rate": ["report-age-91", "report-age-90", "report-age-89", "report-old-used", "report-new-unused", "report-new-used", "report-late-use", "model-downstream", "report-downstream"],
        "stale_content_rate": ["model-fresh", "model-stale", "model-direct", "model-truncated"],
        "orphaned_content_rate": ["report-old-used", "report-certified", "report-age-91", "report-reused-1", "report-reused-2", "model-unbound"],
        "individual_access_policy_violation_rate": ["ws-finance-prod", "ws-excess-access", "ws-group-access", "ws-exception-access"],
        "personal_workspace_sharing_rate": ["ws-personal-owner", "ws-personal-ws", "ws-personal-item", "ws-personal-both", "ws-personal-exception", "ws-personal-incomplete"],
        "non_compliant_workspace_rate": ["ws-finance-prod", "ws-missing-admin", "ws-missing-tag", "ws-multi-violation", "ws-exception-structure"],
        "elevated_access_sprawl": ["ws-platform-prod", "idris", "nico", "ws-commercial-prod"],
        "refresh_failure_rate": ["model-fresh", "model-failed-long", "model-unknown", "model-truncated"],
        "long_running_refresh_rate": ["model-long", "model-short", "model-failed-long"],
        "model_reuse_rate": ["model-reused", "model-single", "model-single-exception", "model-unbound", "report-rebound"],
        "gateway_dependency_rate": ["model-cloud-clean", "model-cloud-gateway", "model-gateway-required", "model-missing-source"],
        "incident_frequency": ["INC-001", "INC-002", "INC-003", "INC-004"],
        "gateway_availability": ["gw-east", "gw-west"],
        "capacity_throttling_rate": ["cap-platform", "cap-finance"],
        "active_monthly_users": ["lina", "mina", "ada"],
        "endorsed_content_consumption": ["report-certified", "report-promoted", "report-plain", "report-endorse-later"],
        "consumption_to_creation_ratio": ["ws-finance-prod", "ws-commercial-dev", "ws-people-prod", "ws-operations-sandbox"],
        "concentration_of_attention": ["report-concentrated", "report-tied-a", "report-tied-b", "ws-operations-sandbox"],
        "cost_per_active_user": ["cap-finance", "cap-commercial"],
        "unused_capacity_cost": ["cap-operations", "cap-platform", "cap-finance", "cap-commercial"],
        "capacity_utilization_efficiency": ["cap-finance", "cap-operations", "cap-platform", "cap-commercial"],
        "workload_to_license_alignment": ["ws-finance-prod", "ws-people-prod", "ws-either", "ws-operations-sandbox", "ravi", "cap-commercial"],
    }
    return {
        "entities": ids,
        "kpis": kpis,
        "critical_conditions": {
            "open_severity_1_incident": "INC-004",
            "excessive_rejected_operations": "cap-platform",
            "production_gateway_outage": "gw-east",
            "unauthorized_guest_administrator": "idris",
        },
        "validation_only": [
            "fixtures/validation/activity-blank-user.json",
            "fixtures/validation/capacity-invalid-operations.json",
            "fixtures/validation/endorsement-unknown.json",
            "fixtures/validation/license-spend-no-users.json",
            "fixtures/validation/missing-ownership.json",
            "fixtures/validation/missing-permission.json",
            "fixtures/validation/missing-license.json",
            "fixtures/validation/expired-exception.json",
        ],
    }


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    result = generate(root)
    print(f"activity={result['activity_events']} refreshes={result['refresh_attempts']} snapshots={result['snapshot_count']}")
