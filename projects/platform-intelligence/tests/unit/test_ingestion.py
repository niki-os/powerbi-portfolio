"""Focused DE-04 catalog, planning, ingestion, recovery, and resilience tests."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from platform_intelligence.auth import SimulatedAuthProvider
from platform_intelligence.catalog_execution import load_executable_catalog, validate_executable_catalog
from platform_intelligence.clock import FixedClock, RecordingSleeper
from platform_intelligence.execution import build_client
from platform_intelligence.faults import FailureInjector, FaultRule
from platform_intelligence.ingest import IngestionEngine
from platform_intelligence.rate_limit import RateLimiter
from platform_intelligence.retry import RetryPolicy, classify_status, send_with_retry
from platform_intelligence.models import ApiRequest, ApiResponse
from platform_intelligence.tenant_state import generate_tenant_state

ROOT = Path(__file__).resolve().parents[2]
CLOCK = FixedClock(datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc))


def _engine(tmp_path: Path, *, profile="core", state=None, faults=None, workers=1, batch_size=2, preview=None):
    state = state or generate_tenant_state(size="demo")
    auth = SimulatedAuthProvider(CLOCK)
    preview_enabled = set(preview or ())
    if profile == "extended":
        preview_enabled |= {"fabric.admin_items", "powerbi.admin_unused_artifacts"}
    client = build_client(ROOT, tenant_state=state, auth=auth, preview_enabled=preview_enabled, faults=faults, executable=True)
    engine = IngestionEngine(
        ROOT,
        tmp_path,
        client,
        profile=profile,
        clock=CLOCK,
        sleeper=RecordingSleeper(),
        workers=workers,
        batch_size=batch_size,
        evaluation_time=CLOCK.now(),
    )
    return engine, state, client


def test_executable_catalog_resolves_placeholder_convention():
    catalog = load_executable_catalog(ROOT)
    assert catalog["catalog_version"] == "source-catalog-2"
    assert validate_executable_catalog(catalog, ROOT) == []
    paths = [((item.get("endpoint") or {}).get("path") or "") for item in catalog["sources"]]
    assert all("{group_id}" not in path and "{dataset_id}" not in path and "{workspace_id}" not in path for path in paths)
    members = next(item for item in catalog["sources"] if item["id"] == "graph.group_members")
    assert members["endpoint"]["path"] == "/v1.0/groups/{id}/members"


def test_plan_does_not_invent_undiscovered_resource_ids(tmp_path):
    engine, _, _ = _engine(tmp_path)
    plan = engine.plan(mode="full")
    pending = [item for item in plan["tasks"] if item["status"] == "pending_discovery"]
    assert pending
    assert all(item["resource_ids"] == [] for item in pending)
    assert plan["uses_legacy_registry"] is False


def test_core_discovery_and_fanout_use_api_identifiers(tmp_path):
    engine, state, client = _engine(tmp_path)
    result = engine.execute(mode="full")
    discovered = set(engine.discovered["powerbi.modified_workspaces"])
    expected = {item["id"] for item in state.workspaces}
    assert discovered == expected
    access = [task for task in result.tasks if task.source_id == "powerbi.workspace_access"]
    assert {task.resource_id for task in access} == expected
    members = [task for task in result.tasks if task.source_id == "graph.group_members"]
    assert {task.resource_id for task in members} == {item["id"] for item in state.groups}
    assert all(call.source_id for call in client.calls)
    assert result.summary["uses_legacy_registry"] is False


def test_scanner_batches_reconcile_requested_workspaces(tmp_path):
    engine, state, _ = _engine(tmp_path, batch_size=2)
    result = engine.execute(mode="full", source_ids=["powerbi.modified_workspaces", "powerbi.workspace_scanner"])
    scanner = next(task for task in result.tasks if task.source_id == "powerbi.workspace_scanner")
    assert scanner.status == "complete"
    assert len(state.workspaces) > 2
    submit_calls = [call for call in engine.client.calls if call.url.endswith("/getInfo")]
    assert len(submit_calls) >= 2
    returned = []
    for artifact in scanner.artifacts:
        if artifact.get("kind") == "result":
            returned.extend(artifact.get("workspace_ids") or [])
    assert set(returned) == {item["id"] for item in state.workspaces}


def test_incremental_workspace_scan_skips_unchanged_resources(tmp_path):
    engine, state, _ = _engine(tmp_path)
    first = engine.execute(mode="full", source_ids=["powerbi.modified_workspaces", "powerbi.workspace_scanner"])
    assert first.status in {"complete", "partial_success"}
    changed = state.workspaces[0]["id"]
    state.workspaces[0]["modifiedDateTime"] = "2026-12-15T12:40:00Z"
    later = CLOCK.now() + timedelta(hours=1)
    engine.evaluation_time = later
    engine.observation = later.strftime("%Y-%m-%dT%H:%M:%SZ")
    engine.client.transport.state.simulation_time = later.strftime("%Y-%m-%dT%H:%M:%SZ")
    second = engine.execute(mode="incremental", source_ids=["powerbi.modified_workspaces", "powerbi.workspace_scanner"])
    modified = next(task for task in second.tasks if task.source_id == "powerbi.modified_workspaces")
    scanner = next(task for task in second.tasks if task.source_id == "powerbi.workspace_scanner")
    assert modified.status in {"complete", "complete_empty"}
    assert engine.discovered["powerbi.modified_workspaces"] == [changed]
    assert scanner.status == "complete"
    scanned = []
    for artifact in scanner.artifacts:
        if artifact.get("kind") == "result":
            scanned.extend(artifact.get("workspace_ids") or [])
    assert scanned == [changed]


def test_activity_overlap_collects_late_event_without_duplicate_commit(tmp_path):
    engine, state, _ = _engine(tmp_path)
    first = engine.execute(mode="full", source_ids=["powerbi.activity_events"])
    assert first.tasks[0].status == "complete"
    late_id = "late-event-1"
    state.activity.append(
        {
            "Id": late_id,
            "CreationTime": "2026-12-15T18:00:00",
            "Activity": "ViewReport",
            "Operation": "ViewReport",
            "UserId": state.users[0]["userPrincipalName"],
            "WorkspaceId": state.workspaces[0]["id"],
        }
    )
    second = engine.execute(mode="incremental", source_ids=["powerbi.activity_events"])
    bodies = []
    for task in second.tasks:
        for artifact in task.artifacts:
            payload = json.loads((tmp_path / artifact["path"]).read_text(encoding="utf-8"))
            bodies.extend(item.get("Id") for item in payload.get("activityEventEntities") or [])
    assert late_id in bodies
    third = engine.execute(mode="incremental", source_ids=["powerbi.activity_events"])
    assert third.tasks[0].status == "duplicate"


def test_pagination_interrupt_and_resume_does_not_advance_early(tmp_path):
    engine, _, _ = _engine(tmp_path)
    engine.interrupt_after_pages = 1
    interrupted = engine.execute(mode="full", source_ids=["graph.users"])
    assert interrupted.tasks[0].status == "partial"
    checkpoint = engine.checkpoints.load("graph.users")
    assert checkpoint.committed_watermark is None
    engine.interrupt_after_pages = None
    resumed = engine.resume()
    users = next(task for task in resumed.tasks if task.source_id == "graph.users")
    assert users.status in {"complete", "duplicate"}
    assert engine.checkpoints.load("graph.users").committed_watermark


def test_scanner_resume_polls_existing_job(tmp_path):
    engine, _, client = _engine(tmp_path)
    engine.interrupt_after_scanner_submit = True
    interrupted = engine.execute(mode="full", source_ids=["powerbi.modified_workspaces", "powerbi.workspace_scanner"])
    scanner = next(task for task in interrupted.tasks if task.source_id == "powerbi.workspace_scanner")
    assert scanner.status == "partial"
    submits = [call for call in client.calls if call.method == "POST" and call.url.endswith("/getInfo")]
    assert len(submits) == 1
    engine.interrupt_after_scanner_submit = False
    resumed = engine.resume()
    submits_after = [call for call in client.calls if call.method == "POST" and call.url.endswith("/getInfo")]
    first_batch = submits[0].body["workspaces"]
    repeated = [call for call in submits_after if call.body and call.body.get("workspaces") == first_batch]
    assert len(repeated) == 1
    assert any(task.source_id == "powerbi.workspace_scanner" and task.status == "complete" for task in resumed.tasks)


def test_checkpoint_reconciles_after_commit_interrupt(tmp_path):
    engine, _, _ = _engine(tmp_path)
    engine.interrupt_before_checkpoint = True
    interrupted = engine.execute(mode="full", source_ids=["powerbi.capacities"])
    assert interrupted.tasks[0].status == "partial"
    assert engine.checkpoints.load("powerbi.capacities").committed_watermark is None
    engine.interrupt_before_checkpoint = False
    resumed = engine.resume()
    assert engine.checkpoints.load("powerbi.capacities").committed_watermark
    assert resumed.tasks[0].status in {"complete", "complete_empty"}


def test_transient_throttling_honors_retry_after(tmp_path):
    faults = FailureInjector([FaultRule(source_id="powerbi.capacities", kind="http_429", retry_after="2", once=True)], enabled=True)
    engine, _, _ = _engine(tmp_path, faults=faults)
    result = engine.execute(mode="full", source_ids=["powerbi.capacities"])
    assert result.tasks[0].status == "complete"
    assert engine.sleeper.delays
    assert 2 in engine.sleeper.delays


def test_persistent_failure_is_isolated(tmp_path):
    faults = FailureInjector([FaultRule(source_id="graph.groups", kind="http_500")], enabled=True)
    engine, _, _ = _engine(tmp_path, faults=faults)
    result = engine.execute(mode="full", source_ids=["graph.groups", "graph.group_members", "powerbi.capacities"])
    statuses = {task.source_id: task.status for task in result.tasks}
    assert statuses["graph.groups"] == "failed"
    assert statuses["graph.group_members"] == "blocked"
    assert statuses["powerbi.capacities"] == "complete"
    assert result.status == "partial_success"
    assert engine.checkpoints.load("powerbi.capacities").committed_watermark
    assert engine.checkpoints.load("graph.groups").committed_watermark is None


def test_restricted_refresh_history_is_unauthorized_not_empty(tmp_path):
    engine, state, _ = _engine(tmp_path)
    result = engine.execute(mode="full", source_ids=["powerbi.admin_datasets", "powerbi.refresh_history"])
    restricted = [task for task in result.tasks if task.source_id == "powerbi.refresh_history" and task.status == "unauthorized"]
    assert restricted
    assert all(task.status != "complete_empty" for task in restricted)


def test_extended_preview_failure_does_not_block_core(tmp_path):
    faults = FailureInjector([FaultRule(source_id="fabric.admin_items", kind="http_500")], enabled=True)
    engine, _, _ = _engine(tmp_path, profile="extended", faults=faults)
    result = engine.execute(mode="full", source_ids=["fabric.admin_items", "powerbi.capacities"])
    statuses = {task.source_id: task.status for task in result.tasks}
    assert statuses["fabric.admin_items"] == "failed"
    assert statuses["powerbi.capacities"] == "complete"


def test_core_profile_disables_preview_sources(tmp_path):
    engine, _, _ = _engine(tmp_path, profile="core")
    result = engine.execute(mode="full", source_ids=["fabric.admin_items", "powerbi.admin_unused_artifacts", "powerbi.capacities"])
    statuses = {task.source_id: task.status for task in result.tasks}
    assert statuses["fabric.admin_items"] == "disabled"
    assert statuses["powerbi.admin_unused_artifacts"] == "disabled"
    assert statuses["powerbi.capacities"] == "complete"


def test_idempotent_rerun_and_later_snapshot(tmp_path):
    engine, _, _ = _engine(tmp_path)
    first = engine.execute(mode="full", source_ids=["powerbi.capacities"])
    second = engine.execute(mode="full", source_ids=["powerbi.capacities"])
    assert first.tasks[0].status == "complete"
    assert second.tasks[0].status == "duplicate"
    later = CLOCK.now() + timedelta(days=1)
    engine.evaluation_time = later
    engine.observation = later.strftime("%Y-%m-%dT%H:%M:%SZ")
    third = engine.execute(mode="full", source_ids=["powerbi.capacities"])
    assert third.tasks[0].status == "complete"


def test_backfill_outside_retention_is_unavailable(tmp_path):
    engine, _, _ = _engine(tmp_path)
    start = (CLOCK.now() - timedelta(days=40)).date()
    result = engine.execute(mode="backfill", source_ids=["powerbi.activity_events"], window=(start, start))
    assert result.tasks[0].status == "unavailable"
    assert engine.checkpoints.load("powerbi.activity_events").committed_watermark is None


def test_unsupported_sources_are_explicit(tmp_path):
    engine, _, _ = _engine(tmp_path)
    result = engine.execute(mode="full", source_ids=["graph.license_details", "powerbi.gateways"])
    assert {task.status for task in result.tasks} == {"unsupported"}


def test_rate_limiter_records_waits_when_limit_exceeded():
    limiter = RateLimiter({"powerbi.default": {"limit": 1, "window_seconds": 60}}, CLOCK, RecordingSleeper())
    limiter.acquire("powerbi.default")
    limiter.acquire("powerbi.default")
    assert limiter.waits == 1


def test_retry_classification_does_not_treat_authorization_as_throttle():
    assert classify_status(403, idempotent=True) == "authorization"
    assert classify_status(429, idempotent=True) == "throttling"
    assert classify_status(401, idempotent=True) == "authentication"


def test_concurrent_and_sequential_capacity_coverage(tmp_path):
    sequential, state, _ = _engine(tmp_path / "seq", workers=1)
    concurrent, _, _ = _engine(tmp_path / "conc", workers=3)
    first = sequential.execute(mode="full", source_ids=["powerbi.capacities", "graph.users", "graph.groups"])
    second = concurrent.execute(mode="full", source_ids=["powerbi.capacities", "graph.users", "graph.groups"])
    assert first.summary["discovered"]["graph.users"] == second.summary["discovered"]["graph.users"] == len(state.users)
    assert first.summary["status_counts"].get("complete", 0) == second.summary["status_counts"].get("complete", 0)


def test_supplementary_intake_is_not_an_api_response(tmp_path):
    engine, _, _ = _engine(tmp_path)
    result = engine.execute(mode="full", source_ids=["supplementary.ownership_registry"])
    assert result.tasks[0].status == "complete"
    assert "not a Microsoft API response" in result.tasks[0].detail
