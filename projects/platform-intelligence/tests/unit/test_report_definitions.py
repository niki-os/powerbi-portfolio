"""Independent report definition acquisition checks."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from platform_intelligence.auth import SimulatedAuthProvider
from platform_intelligence.clock import FixedClock, RecordingSleeper
from platform_intelligence.execution import build_client
from platform_intelligence.ingest import IngestionEngine
from platform_intelligence.report_definition_capabilities import load_report_definition_capabilities
from platform_intelligence.report_definition_evidence import content_fingerprint, unsafe_part_path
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
    "report_allowlist": [],
}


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
        report_definitions=capabilities or ENABLED,
    )
    return engine, state, client


def test_report_definitions_are_disabled_by_default():
    loaded = load_report_definition_capabilities(ROOT)
    assert loaded["capabilities"]["enabled"] is False


def test_invalid_report_definition_configuration_is_rejected():
    with pytest.raises(ContractError):
        load_report_definition_capabilities(ROOT, override={"enabled": "yes"})


def test_disabled_capability_makes_no_definition_requests(tmp_path):
    engine, _, client = _engine(tmp_path, {**ENABLED, "enabled": False})
    result = engine.execute(mode="full", source_ids=["powerbi.modified_workspaces", "powerbi.workspace_scanner", "fabric.report_definition"])
    definition = next(task for task in result.tasks if task.source_id == "fabric.report_definition")
    assert definition.status == "disabled"
    assert not [call for call in client.calls if "getDefinition" in call.url]


def test_initial_definition_uses_documented_endpoint_and_preserves_parts(tmp_path):
    engine, state, client = _engine(tmp_path)
    result = engine.execute(mode="full", source_ids=["powerbi.modified_workspaces", "powerbi.workspace_scanner", "fabric.report_definition"])
    definitions = [task for task in result.tasks if task.source_id == "fabric.report_definition"]
    assert any(task.status == "complete" for task in definitions)
    submit = next(call for call in client.calls if call.method == "POST" and call.url.endswith("/getDefinition"))
    assert submit.path == f"/v1/workspaces/{submit.path.split('/')[3]}/reports/{submit.path.split('/')[5]}/getDefinition"
    assert "https://api.fabric.microsoft.com" in submit.url
    complete = next(task for task in definitions if task.status == "complete")
    payload = json.loads((tmp_path / next(item["path"] for item in complete.artifacts if item.get("kind") == "definition")).read_text(encoding="utf-8"))
    assert payload["definition"]["parts"]
    assert payload["definition"]["format"] in {"PBIR", "PBIR-Legacy"}
    fingerprint = content_fingerprint(payload)
    assert fingerprint["fingerprint"]
    assert any(task.status == "unauthorized" for task in definitions)
    assert any(task.status == "unsupported" for task in definitions)
    assert unsafe_part_path("../outside.json") == "traversal"
    assert state.version == "kinfield-tenant-state-4"


def test_targeted_report_ids_do_not_break_scanner_discovery(tmp_path):
    engine, state, client = _engine(tmp_path)
    sources = ["powerbi.modified_workspaces", "powerbi.workspace_scanner", "fabric.report_definition"]
    engine.execute(mode="full", source_ids=sources)
    target = next(item for item in state.reports if item["name"] == "Sales Performance" and item["workspaceId"] == state.workspaces[0]["id"])
    other = next(item for item in state.reports if item["name"] == "Customer Overview" and item["workspaceId"] == state.workspaces[0]["id"])
    before_other = engine._checkpoint("fabric.report_definition", other["id"]).committed_watermark
    result = engine.execute(mode="targeted", source_ids=sources, resource_ids=[target["id"]])
    scanner = next(task for task in result.tasks if task.source_id == "powerbi.workspace_scanner")
    definitions = [task for task in result.tasks if task.source_id == "fabric.report_definition" and task.status == "complete"]
    coverage = json.loads((tmp_path / "bronze" / "manifests" / "report-definition-coverage.json").read_text(encoding="utf-8"))
    assert scanner.status == "complete"
    assert [task.resource_id for task in definitions] == [target["id"]]
    assert engine._checkpoint("fabric.report_definition", other["id"]).committed_watermark == before_other
    assert coverage["changed"] == 0
    assert coverage["unchanged"] == 1
    assert not [call for call in client.calls if call.method == "POST" and "getInfo" in call.url and target["id"] in str(call.body)]
