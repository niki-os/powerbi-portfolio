"""Independent semantic model definition acquisition checks."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from platform_intelligence.auth import SimulatedAuthProvider
from platform_intelligence.clock import FixedClock, RecordingSleeper
from platform_intelligence.definition_evidence import content_fingerprint, unsafe_part_path
from platform_intelligence.execution import build_client
from platform_intelligence.ingest import IngestionEngine
from platform_intelligence.semantic_model_definition_capabilities import load_semantic_model_definition_capabilities
from platform_intelligence.source_contracts import ContractError
from platform_intelligence.tenant_state import generate_tenant_state

ROOT = Path(__file__).resolve().parents[2]
CLOCK = FixedClock(datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc))
ENABLED = {
    "enabled": True,
    "acquisition_mode": "initial",
    "reconciliation_interval_days": 30,
    "requested_format": None,
    "workspace_allowlist": [],
    "semantic_model_allowlist": [],
}
SOURCES = ["powerbi.modified_workspaces", "powerbi.workspace_scanner", "fabric.semantic_model_definition"]


def _engine(tmp_path: Path, capabilities=None):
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
        semantic_model_definitions=capabilities or ENABLED,
    )
    return engine, state, client


def test_semantic_model_definitions_are_disabled_by_default():
    loaded = load_semantic_model_definition_capabilities(ROOT)
    assert loaded["capabilities"]["enabled"] is False


def test_invalid_semantic_model_definition_configuration_is_rejected():
    with pytest.raises(ContractError):
        load_semantic_model_definition_capabilities(ROOT, override={"enabled": "yes"})


def test_disabled_capability_makes_no_model_definition_requests(tmp_path):
    engine, _, client = _engine(tmp_path, {**ENABLED, "enabled": False})
    result = engine.execute(mode="full", source_ids=SOURCES)
    definition = next(task for task in result.tasks if task.source_id == "fabric.semantic_model_definition")
    assert definition.status == "disabled"
    assert not [call for call in client.calls if "semanticModels" in call.url and call.url.endswith("/getDefinition")]


def test_initial_model_definition_uses_documented_endpoint_and_preserves_parts(tmp_path):
    engine, state, client = _engine(tmp_path)
    result = engine.execute(mode="full", source_ids=SOURCES)
    definitions = [task for task in result.tasks if task.source_id == "fabric.semantic_model_definition"]
    assert any(task.status == "complete" for task in definitions)
    submit = next(call for call in client.calls if call.method == "POST" and "/semanticModels/" in call.url and call.url.endswith("/getDefinition"))
    assert "/v1/workspaces/" in submit.path
    assert "https://api.fabric.microsoft.com" in submit.url
    complete = next(task for task in definitions if task.status == "complete")
    payload = json.loads((tmp_path / next(item["path"] for item in complete.artifacts if item.get("kind") == "definition")).read_text(encoding="utf-8"))
    assert payload["definition"]["parts"]
    assert payload["definition"]["format"] in {"TMDL", "TMSL"}
    assert content_fingerprint(payload)["fingerprint"]
    assert any(task.status == "unauthorized" for task in definitions)
    assert any(task.status == "unsupported" for task in definitions)
    assert unsafe_part_path("../outside.tmdl") == "traversal"
    assert state.version == "kinfield-tenant-state-5"
    scanner = next(task for task in result.tasks if task.source_id == "powerbi.workspace_scanner")
    assert scanner.status == "complete"


def test_shared_model_is_acquired_once(tmp_path):
    engine, state, client = _engine(tmp_path)
    engine.execute(mode="full", source_ids=SOURCES)
    model_id = state.datasets[0]["id"]
    posts = [call for call in client.calls if call.method == "POST" and model_id in call.url and call.url.endswith("/getDefinition")]
    assert len(posts) == 1
