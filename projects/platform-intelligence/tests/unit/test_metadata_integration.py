"""Independent DE-04.1E integration checks."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pytest

from platform_intelligence.auth import SimulatedAuthProvider
from platform_intelligence.clock import FixedClock, RecordingSleeper
from platform_intelligence.execution import build_client
from platform_intelligence.ingest import IngestionEngine
from platform_intelligence.tenant_state import generate_tenant_state

ROOT = Path(__file__).resolve().parents[2]
CLOCK = FixedClock(datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc))
MODEL = {
    "enabled": True,
    "acquisition_mode": "initial",
    "reconciliation_interval_days": 30,
    "requested_format": None,
    "workspace_allowlist": [],
    "semantic_model_allowlist": [],
}
SOURCES = ["powerbi.modified_workspaces", "powerbi.workspace_scanner", "fabric.semantic_model_definition"]


def test_omitted_model_format_returns_documented_tmdl_default(tmp_path):
    state = generate_tenant_state(size="small")
    client = build_client(ROOT, tenant_state=state, auth=SimulatedAuthProvider(CLOCK), executable=True)
    engine = IngestionEngine(ROOT, tmp_path, client, profile="core", clock=CLOCK, sleeper=RecordingSleeper(), batch_size=100, evaluation_time=CLOCK.now(), semantic_model_definitions=MODEL)
    result = engine.execute(mode="full", source_ids=SOURCES)
    complete = [task for task in result.tasks if task.source_id == "fabric.semantic_model_definition" and task.status == "complete"]
    assert complete
    assert all("format=TMDL" in task.detail and "selection=default" in task.detail for task in complete)
    assert "fabric.long_running_operations" in engine.limiter.selections
    assert "fabric.semantic_model_definition" in engine.limiter.selections


def test_explicit_unsupported_model_format_is_classified(tmp_path):
    state = generate_tenant_state(size="small")
    client = build_client(ROOT, tenant_state=state, auth=SimulatedAuthProvider(CLOCK), executable=True)
    engine = IngestionEngine(
        ROOT,
        tmp_path,
        client,
        profile="core",
        clock=CLOCK,
        sleeper=RecordingSleeper(),
        batch_size=100,
        evaluation_time=CLOCK.now(),
        semantic_model_definitions={**MODEL, "requested_format": "TMSL"},
    )
    # Capability validation rejects undocumented formats before execution.
    from platform_intelligence.semantic_model_definition_capabilities import load_semantic_model_definition_capabilities
    from platform_intelligence.source_contracts import ContractError

    with pytest.raises(ContractError):
        load_semantic_model_definition_capabilities(ROOT, override={"requested_format": "PBIR"})
    result = engine.execute(mode="full", source_ids=SOURCES)
    complete = [task for task in result.tasks if task.source_id == "fabric.semantic_model_definition" and task.status == "complete"]
    assert complete
    assert all("format=TMSL" in task.detail and "selection=explicit" in task.detail for task in complete)
