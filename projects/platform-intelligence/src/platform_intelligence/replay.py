"""Replay generated fixtures through the ingestion framework."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import date, datetime, timezone
from pathlib import Path

from platform_intelligence.clock import FixedClock, Sleeper
from platform_intelligence.config import ProjectConfig
from platform_intelligence.kinfield_transport import KinfieldTransport
from platform_intelligence.runner import execute_source

EXTRACTION_AT = datetime(2026, 12, 16, 0, 0, tzinfo=timezone.utc)
TENANT_SOURCES = (
    "powerbi.modified_workspaces",
    "powerbi.workspace_scanner",
    "powerbi.capacities",
    "powerbi.gateways",
    "fabric.admin_workspaces",
    "graph.users",
    "graph.subscribed_skus",
)
SUPPLEMENTARY = {
    "supplementary.ownership_registry": "ownership_registry.json",
    "supplementary.item_permissions": "item_permissions.json",
    "supplementary.freshness_requirements": "freshness_requirements.json",
    "supplementary.gateway_architecture": "gateway_architecture.json",
    "supplementary.gateway_availability": "gateway_availability.json",
    "supplementary.incidents": "incidents.json",
    "supplementary.capacity_performance": "capacity_performance.json",
    "supplementary.license_expenditure": "license_expenditure.json",
    "supplementary.capacity_expenditure": "capacity_expenditure.json",
    "supplementary.workload_requirements": "workload_requirements.json",
    "supplementary.governance_policy": "governance_policy.json",
    "supplementary.governance_exceptions": "governance_exceptions.json",
    "supplementary.approved_external_admins": "approved_external_admins.json",
    "supplementary.adoption_targets": "adoption_targets.json",
    "supplementary.content_lifecycle": "content_lifecycle.json",
}


def replay_kinfield(
    config: ProjectConfig,
    runtime_root: Path,
    fixture_dir: Path | None = None,
    snapshot_limit: int | None = None,
    activity_windows: list[tuple[date, date]] | None = None,
) -> dict:
    """Walk historical snapshots and activity windows.

    A full replay asks for every snapshot date explicitly. An incremental rerun
    instead continues from the committed watermark and re-reads the overlap day.
    """
    fixture_dir = fixture_dir or (config.root / "fixtures" / "kinfield")
    coverage = json.loads((fixture_dir / "coverage.json").read_text(encoding="utf-8"))
    replay_config = replace(config, overlap_days=0)
    clock = FixedClock(EXTRACTION_AT)
    transport = KinfieldTransport(fixture_dir, "success", None)
    dates = [date.fromisoformat(value) for value in coverage["snapshot_dates"]]
    if snapshot_limit is not None:
        dates = dates[:snapshot_limit]
    manifests = []
    gaps = list(coverage["skipped_access"])
    for day in dates:
        observation = f"{day.isoformat()}T23:59:59Z"
        window = (day, day)
        transport.observation_at = observation
        for source_id in TENANT_SOURCES:
            manifests.append(
                _run(replay_config, source_id, runtime_root, transport, clock, window, observation, fixture_dir)
            )
        scanner = json.loads((fixture_dir / "api" / "scanner" / f"{day.isoformat()}.json").read_text(encoding="utf-8"))
        workspaces = [row["id"] for row in scanner["result"]["workspaces"]]
        skipped = {row["workspace_id"] for row in coverage["skipped_access"] if row["date"] == day.isoformat()}
        for workspace_id in workspaces:
            if workspace_id in skipped:
                continue
            manifests.append(
                _run(
                    replay_config,
                    "powerbi.workspace_access",
                    runtime_root,
                    transport,
                    clock,
                    window,
                    observation,
                    fixture_dir,
                    {"group_id": workspace_id},
                )
            )
            manifests.append(
                _run(
                    replay_config,
                    "fabric.items",
                    runtime_root,
                    transport,
                    clock,
                    window,
                    observation,
                    fixture_dir,
                    {"workspace_id": workspace_id},
                )
            )
        for model in coverage["models"]:
            if model["mode"] != "import":
                continue
            manifests.append(
                _run(
                    replay_config,
                    "powerbi.refresh_history",
                    runtime_root,
                    transport,
                    clock,
                    window,
                    observation,
                    fixture_dir,
                    {"group_id": model["workspace_id"], "dataset_id": model["id"]},
                )
            )
        for person_id, _payload in json.loads((fixture_dir / "api" / "licenses.json").read_text(encoding="utf-8")).items():
            manifests.append(
                _run(
                    replay_config,
                    "graph.license_details",
                    runtime_root,
                    transport,
                    clock,
                    window,
                    observation,
                    fixture_dir,
                    {"user_id": person_id},
                )
            )
        for skipped_user in coverage["license_skipped_user_ids"]:
            gaps.append({"date": day.isoformat(), "reason": "intentional missing license extract", "user_id": skipped_user})
    windows = activity_windows or [(date.fromisoformat(start), date.fromisoformat(end)) for start, end in coverage["activity_windows"]]
    for start, end in windows:
        observation = f"{end.isoformat()}T23:59:59Z"
        manifests.append(
            _run(
                replay_config,
                "powerbi.activity_events",
                runtime_root,
                transport,
                clock,
                (start, end),
                observation,
                fixture_dir,
            )
        )
    for source_id, filename in SUPPLEMENTARY.items():
        manifests.append(
            _run(
                replay_config,
                source_id,
                runtime_root,
                transport,
                clock,
                None,
                f"{coverage['evidence_end']}T23:59:59Z",
                fixture_dir,
                file_path=_relative_or_absolute(config.root, fixture_dir / "supplementary" / filename),
            )
        )
    summary = {
        "activity_windows": [[start.isoformat(), end.isoformat()] for start, end in windows],
        "evidence_gaps": gaps + [{"date": day, "reason": "intentional activity gap"} for day in coverage["activity_gap_dates"]],
        "extracted_at": EXTRACTION_AT.isoformat(),
        "extraction_mode": "full_history_replay",
        "incomplete": [item["source_id"] for item in manifests if item["completeness_status"] != "complete"],
        "manifest_count": len(manifests),
        "snapshot_dates": [day.isoformat() for day in dates],
    }
    runtime_root.mkdir(parents=True, exist_ok=True)
    (runtime_root / "replay-summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return summary


def recover_activity(
    config: ProjectConfig,
    runtime_root: Path,
    fixture_dir: Path | None = None,
) -> dict:
    """Ingest the recovered August 15 activity day through the same framework.

    The original replay leaves that day absent. Recovery writes a later Bronze
    extract. The demonstration availability timestamp is recorded separately
    from the extraction clock.
    """
    fixture_dir = fixture_dir or (config.root / "fixtures" / "kinfield")
    coverage = json.loads((fixture_dir / "coverage.json").read_text(encoding="utf-8"))
    recovery = coverage["recovery"]
    day = date.fromisoformat(recovery["activity_gap_date"])
    available_at = recovery["available_at"]
    clock = FixedClock(datetime.fromisoformat(available_at.replace("Z", "+00:00")))
    recovery_fixtures = fixture_dir / "recovery"
    transport = KinfieldTransport(recovery_fixtures, "success", f"{day.isoformat()}T23:59:59Z")
    manifest = execute_source(
        replace(config, overlap_days=0),
        config.sources["powerbi.activity_events"],
        runtime_root,
        scenario="success",
        window=(day, day),
        clock=clock,
        sleeper=Sleeper(),
        transport=transport,
        profile="kinfield",
        observation_at=f"{day.isoformat()}T23:59:59Z",
        fixture_dir=recovery_fixtures,
    )
    summary = {
        "available_at": available_at,
        "completeness_status": manifest.get("completeness_status"),
        "extracted_at": manifest.get("extracted_at"),
        "observation_at": manifest.get("observation_at"),
        "recovered_day": day.isoformat(),
        "run_id": manifest.get("run_id"),
    }
    (runtime_root / "recovery-summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return summary


def _relative_or_absolute(project_root: Path, path: Path) -> str:
    resolved = path.resolve()
    try:
        return resolved.relative_to(project_root.resolve()).as_posix()
    except ValueError:
        return str(resolved)


def _run(config, source_id, runtime, transport, clock, window, observation, fixture_dir, parameters=None, file_path=None):
    return execute_source(
        config,
        config.sources[source_id],
        runtime,
        scenario="success",
        window=window,
        clock=clock,
        sleeper=Sleeper(),
        transport=transport,
        profile="kinfield",
        observation_at=observation,
        parameters=parameters,
        fixture_dir=fixture_dir,
        file_path=file_path,
    )
