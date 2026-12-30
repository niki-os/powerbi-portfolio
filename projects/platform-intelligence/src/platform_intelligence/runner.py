"""Run sources, write manifests, and commit checkpoints only after success."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from pathlib import Path

from platform_intelligence.bronze import BronzeStore
from platform_intelligence.checkpoints import CheckpointStore
from platform_intelligence.clock import Clock, Sleeper
from platform_intelligence.config import ConfigError, ProjectConfig, SourceSpec
from platform_intelligence.extract import ExtractionContext, run_incremental, run_scanner, run_snapshot
from platform_intelligence.logbook import ExecutionLog
from platform_intelligence.models import ExtractionResult
from platform_intelligence.simulator import SimulatedTransport
from platform_intelligence.supplementary import intake_file


def parse_window(text: str) -> tuple[date, date]:
    if ":" not in text:
        raise ConfigError("Window must look like 2026-04-02:2026-04-03")
    start_text, end_text = text.split(":", 1)
    start = date.fromisoformat(start_text)
    end = date.fromisoformat(end_text)
    if end < start:
        raise ConfigError("Window end is before window start")
    return start, end


def default_window(config: ProjectConfig) -> tuple[date, date]:
    return parse_window(f"{config.smoke_window['start']}:{config.smoke_window['end']}")


def new_run_id(clock: Clock) -> str:
    stamp = clock.now().strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}-{uuid.uuid4().hex[:8]}"


def _period_for(result: ExtractionResult, strategy: str) -> str:
    if result.extra.get("period"):
        return str(result.extra["period"])
    if result.observation_start and result.observation_end and strategy == "incremental_daily":
        return f"{result.observation_start}_{result.observation_end}"
    return "snapshot"


def _summary(source_id: str, manifest: dict) -> str:
    return (
        f"{source_id}: status={manifest['extraction_status']} "
        f"completeness={manifest['completeness_status']} "
        f"pages={manifest['page_count']} records={manifest['record_count']} "
        f"retries={manifest['retry_count']} throttles={manifest['throttle_count']} "
        f"logical={manifest['logical_commit']} "
        f"watermark {manifest['previous_watermark']} -> {manifest['committed_watermark']}"
    )


def _manifest(
    config: ProjectConfig,
    source: SourceSpec,
    run_id: str,
    started: datetime,
    finished: datetime,
    result: ExtractionResult,
    previous_watermark: str | None,
    committed_watermark: str | None,
    logical_commit: str,
    period: str,
) -> dict:
    return {
        "run_id": run_id,
        "source_id": source.id,
        "source_family": source.family,
        "source_classification": source.classification,
        "extraction_strategy": source.strategy,
        "config_version": config.config_version,
        "started_at": started.isoformat(),
        "completed_at": finished.isoformat(),
        "extracted_at": finished.isoformat(),
        "observation_at": result.extra.get("observation_at"),
        "observation_start": result.observation_start,
        "observation_end": result.observation_end,
        "period": period,
        "snapshot_id": result.payload_sha256[:16] if result.payload_sha256 else None,
        "extraction_status": result.status,
        "completeness_status": "complete" if result.complete and logical_commit in {"committed", "duplicate"} else "incomplete",
        "page_count": result.page_count,
        "record_count": result.record_count,
        "retry_count": result.retry_count,
        "throttle_count": result.throttle_count,
        "error_class": result.error_class,
        "error_detail": result.error_detail,
        "artifacts": [
            {
                "path": item.relative_path,
                "sha256": item.sha256,
                "status_code": item.status_code,
                "record_count": item.record_count,
                "byte_size": item.byte_size,
            }
            for item in result.artifacts
        ],
        "source_file_bytes": result.extra.get("source_file_bytes"),
        "source_coverage": result.extra.get("source_coverage", "not_assessed"),
        "previous_watermark": previous_watermark,
        "proposed_watermark": result.proposed_watermark,
        "committed_watermark": committed_watermark,
        "logical_commit": logical_commit,
        "origin": result.extra.get("origin", "simulator"),
        "simulated": result.extra.get("simulated", True),
        "evidence_origin": result.extra.get("evidence_origin", result.extra.get("origin", "simulator")),
        "extra": result.extra,
    }


def bind_source(source: SourceSpec, parameters: dict | None = None, file_path: str | None = None) -> SourceSpec:
    if not parameters and not file_path:
        return source
    raw = dict(source.raw)
    if parameters:
        current = dict(raw.get("parameters") or {})
        current.update(parameters)
        raw["parameters"] = current
    if file_path:
        raw["file"] = file_path
    return SourceSpec(source.id, source.family, source.classification, source.strategy, raw)


def execute_source(
    config: ProjectConfig,
    source: SourceSpec,
    runtime_root: Path,
    scenario: str = "success",
    window: tuple[date, date] | None = None,
    clock: Clock | None = None,
    sleeper: Sleeper | None = None,
    transport=None,
    run_id: str | None = None,
    profile: str = "smoke",
    observation_at: str | None = None,
    parameters: dict | None = None,
    fixture_dir: Path | None = None,
    file_path: str | None = None,
    transport_mode: str = "fixture",
) -> dict:
    clock = clock or Clock()
    sleeper = sleeper or Sleeper()
    run_id = run_id or new_run_id(clock)
    source = bind_source(source, parameters, file_path)
    store = BronzeStore(runtime_root)
    checkpoints = CheckpointStore(runtime_root)
    origin = "simulator"
    if transport is None:
        if transport_mode == "tenant-state":
            from platform_intelligence.execution import build_client

            transport = build_client(config.root, mode="demonstration")
            origin = getattr(transport, "origin", "simulated_api")
        elif profile == "kinfield":
            from platform_intelligence.kinfield_transport import KinfieldTransport

            transport = KinfieldTransport(fixture_dir or (config.root / "fixtures" / "kinfield"), scenario, observation_at)
        else:
            transport = SimulatedTransport(fixture_dir or (config.root / "fixtures" / "smoke" / "api"), scenario)
    else:
        origin = getattr(transport, "origin", "simulator")
    log = ExecutionLog(runtime_root, run_id, clock, origin=origin)
    if observation_at and hasattr(transport, "observation_at"):
        transport.observation_at = observation_at
    started = clock.now()
    checkpoint = checkpoints.load(source.id)
    previous = checkpoint.committed_watermark
    log.event("source_started", source_id=source.id, strategy=source.strategy, scenario=scenario)
    active_window = window or default_window(config)
    context = ExtractionContext(config, store, log, transport, clock, sleeper, scenario, run_id)
    if source.strategy == "snapshot_paginated":
        result = run_snapshot(context, source, active_window)
    elif source.strategy == "incremental_daily":
        result = run_incremental(context, source, active_window, previous)
    elif source.strategy == "async_scan":
        result = run_scanner(context, source, active_window)
    elif source.strategy in {"supplementary_records", "supplementary_document"}:
        result = intake_file(source, config.root, store, log, clock, run_id)
    else:
        result = ExtractionResult(status="failed", error_class="invalid_configuration", error_detail=f"Unknown strategy {source.strategy}")
    if window and source.strategy in {"snapshot_paginated", "async_scan", "incremental_daily"}:
        result.extra.setdefault("period", f"{window[0].isoformat()}_{window[1].isoformat()}")
        result.observation_start = result.observation_start or window[0].isoformat()
        result.observation_end = result.observation_end or window[1].isoformat()
    if observation_at:
        result.extra["observation_at"] = observation_at
    elif result.observation_end:
        result.extra.setdefault("observation_at", f"{result.observation_end}T23:59:59Z")
    result.extra["origin"] = origin
    result.extra["simulated"] = bool(getattr(transport, "simulated", True))
    result.extra["evidence_origin"] = getattr(transport, "evidence_origin", origin)
    reported_coverage = getattr(transport, "last_source_coverage", None)
    if reported_coverage:
        result.extra["source_coverage"] = reported_coverage
    else:
        result.extra.setdefault("source_coverage", "complete" if result.complete else "incomplete")
    logical = "not_committed"
    committed = previous
    if result.complete:
        if source.strategy.startswith("supplementary"):
            start = result.payload_sha256
            end = result.payload_sha256
        else:
            start = result.observation_start
            end = result.observation_end
        if checkpoint.has_commit(start, end, result.payload_sha256):
            logical = "duplicate"
            result.extra["duplicate_of_payload"] = result.payload_sha256
        else:
            if source.strategy.startswith("supplementary"):
                checkpoint.commits.append(
                    {
                        "run_id": run_id,
                        "observation_start": result.payload_sha256,
                        "observation_end": result.payload_sha256,
                        "payload_sha256": result.payload_sha256,
                        "snapshot_id": result.payload_sha256[:16],
                    }
                )
            else:
                checkpoint.commits.append(
                    {
                        "run_id": run_id,
                        "observation_start": result.observation_start,
                        "observation_end": result.observation_end,
                        "payload_sha256": result.payload_sha256,
                        "snapshot_id": result.payload_sha256[:16],
                    }
                )
            if result.proposed_watermark:
                checkpoint.committed_watermark = result.proposed_watermark
            logical = "committed"
            committed = checkpoint.committed_watermark
    finished = clock.now()
    period = _period_for(result, source.strategy)
    manifest = _manifest(config, source, run_id, started, finished, result, previous, committed, logical, period)
    try:
        manifest_path = store.write_manifest(source.id, period, run_id, manifest)
    except OSError as exc:
        log.event("manifest_failed", source_id=source.id, detail=str(exc))
        manifest["extraction_status"] = "failed"
        manifest["completeness_status"] = "incomplete"
        manifest["logical_commit"] = "not_committed"
        manifest["error_class"] = "permanent_failure"
        manifest["error_detail"] = "Manifest persistence failed."
        return manifest
    if logical == "committed":
        for artifact in result.artifacts:
            if artifact.sha256 and not store.evidence.store.payload_exists(artifact.sha256):
                raise RuntimeError("Checkpoint cannot advance before required Bronze evidence is persisted.")
        checkpoints.save(checkpoint)
        log.event("checkpoint_committed", source_id=source.id, watermark=committed, payload_sha256=result.payload_sha256)
    manifest["manifest_path"] = manifest_path
    log.event("source_finished", source_id=source.id, status=manifest["extraction_status"], logical_commit=logical)
    manifest["summary"] = _summary(source.id, manifest)
    return manifest


def execute_many(
    config: ProjectConfig,
    source_ids: list[str],
    runtime_root: Path,
    scenario: str = "success",
    window: tuple[date, date] | None = None,
    clock: Clock | None = None,
    sleeper: Sleeper | None = None,
    transport_mode: str = "fixture",
) -> list[dict]:
    clock = clock or Clock()
    parent_run = new_run_id(clock)
    log = ExecutionLog(runtime_root, parent_run, clock)
    log.event("run_started", sources=source_ids, scenario=scenario)
    manifests = []
    for source_id in source_ids:
        source = config.sources[source_id]
        transport = None if transport_mode == "tenant-state" else SimulatedTransport(config.root / "fixtures" / "smoke" / "api", scenario)
        manifests.append(
            execute_source(
                config,
                source,
                runtime_root,
                scenario=scenario,
                window=window,
                clock=clock,
                sleeper=sleeper,
                transport=transport,
                transport_mode=transport_mode,
            )
        )
    failed = [item["source_id"] for item in manifests if item["completeness_status"] != "complete"]
    log.event("run_finished", failed=failed, source_count=len(manifests))
    return manifests
