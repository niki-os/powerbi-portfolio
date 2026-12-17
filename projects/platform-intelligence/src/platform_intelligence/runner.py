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
            {"path": item.relative_path, "sha256": item.sha256, "status_code": item.status_code, "record_count": item.record_count}
            for item in result.artifacts
        ],
        "previous_watermark": previous_watermark,
        "proposed_watermark": result.proposed_watermark,
        "committed_watermark": committed_watermark,
        "logical_commit": logical_commit,
        "origin": "simulator",
        "simulated": True,
        "extra": result.extra,
    }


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
) -> dict:
    clock = clock or Clock()
    sleeper = sleeper or Sleeper()
    run_id = run_id or new_run_id(clock)
    store = BronzeStore(runtime_root)
    checkpoints = CheckpointStore(runtime_root)
    log = ExecutionLog(runtime_root, run_id, clock)
    if transport is None:
        transport = SimulatedTransport(config.root / "fixtures" / "smoke" / "api", scenario)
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
) -> list[dict]:
    clock = clock or Clock()
    parent_run = new_run_id(clock)
    log = ExecutionLog(runtime_root, parent_run, clock)
    log.event("run_started", sources=source_ids, scenario=scenario)
    manifests = []
    for source_id in source_ids:
        source = config.sources[source_id]
        transport = SimulatedTransport(config.root / "fixtures" / "smoke" / "api", scenario)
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
            )
        )
    failed = [item["source_id"] for item in manifests if item["completeness_status"] != "complete"]
    log.event("run_finished", failed=failed, source_count=len(manifests))
    return manifests
