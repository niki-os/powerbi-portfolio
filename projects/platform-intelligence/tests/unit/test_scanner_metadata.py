"""Independent Scanner metadata acquisition checks."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from platform_intelligence.auth import SimulatedAuthProvider
from platform_intelligence.clock import FixedClock, RecordingSleeper
from platform_intelligence.execution import build_client
from platform_intelligence.ingest import IngestionEngine
from platform_intelligence.scanner_capabilities import load_scanner_capabilities, query_pairs
from platform_intelligence.scanner_completeness import assess_scan_payload
from platform_intelligence.source_contracts import ContractError
from platform_intelligence.tenant_state import generate_tenant_state

ROOT = Path(__file__).resolve().parents[2]
CLOCK = FixedClock(datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc))
EXPECTED_QUERY = (
    ("lineage", "True"),
    ("datasourceDetails", "True"),
    ("datasetSchema", "True"),
    ("datasetExpressions", "True"),
    ("getArtifactUsers", "True"),
)


def _engine(tmp_path: Path, capabilities=None, state=None):
    state = state or generate_tenant_state(size="demo")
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
        scanner_capabilities=capabilities,
    )
    return engine, state, client


def test_default_capabilities_are_enabled_and_mapped():
    loaded = load_scanner_capabilities(ROOT)
    assert loaded["capabilities"] == {
        "lineage": True,
        "datasource_details": True,
        "dataset_schema": True,
        "dataset_expressions": True,
        "artifact_users": True,
    }
    assert loaded["query"] == EXPECTED_QUERY
    assert query_pairs(loaded["capabilities"]) == EXPECTED_QUERY


def test_invalid_flag_is_rejected():
    with pytest.raises(ContractError):
        load_scanner_capabilities(ROOT, {"scanner_capabilities": {"lineage": "true"}})


def test_expressions_without_schema_are_rejected():
    with pytest.raises(ContractError):
        IngestionEngine(
            ROOT,
            Path("."),
            build_client(ROOT, tenant_state=generate_tenant_state(size="small"), auth=SimulatedAuthProvider(CLOCK), executable=True),
            scanner_capabilities={
                "lineage": True,
                "datasource_details": True,
                "dataset_schema": False,
                "dataset_expressions": True,
                "artifact_users": True,
            },
        )


def test_scanner_submit_uses_documented_query_and_preserves_nested_metadata(tmp_path):
    engine, state, client = _engine(tmp_path)
    result = engine.execute(mode="full", source_ids=["powerbi.modified_workspaces", "powerbi.workspace_scanner"])
    scanner = next(task for task in result.tasks if task.source_id == "powerbi.workspace_scanner")
    assert scanner.status == "complete"
    submits = [call for call in client.calls if call.method == "POST" and call.url.endswith("/getInfo")]
    assert submits
    assert submits[0].query == EXPECTED_QUERY
    assert set(submits[0].body) == {"workspaces"}
    payloads = []
    for artifact in scanner.artifacts:
        if artifact.get("kind") == "result":
            payloads.append(json.loads((tmp_path / artifact["path"]).read_text(encoding="utf-8")))
            meta = json.loads((tmp_path / artifact["path"]).with_name(Path(artifact["path"]).name.replace(".json", ".meta.json")).read_text(encoding="utf-8"))
            assert meta["capability_fingerprint"] == engine.scanner_capabilities["fingerprint"]
    models = [dataset for payload in payloads for workspace in payload["workspaces"] for dataset in workspace.get("datasets") or []]
    detailed = next(item for item in models if item.get("tables"))
    assert detailed["tables"][0]["measures"][0]["name"] == "Revenue"
    assert "SUM(Sales[Amount])" in detailed["tables"][0]["measures"][0]["expression"]
    assert "SalesSource" in detailed["tables"][0]["source"][0]["expression"]
    assert "Sql.Database" in detailed["expressions"][0]["expression"]
    assert any("datasourceInstances" in payload for payload in payloads)
    assert len({item["id"] for item in models}) == len(state.datasets)
    coverage = assess_scan_payload(payloads[0], engine.scanner_capabilities["capabilities"])
    assert coverage["semantic_models_observed"] == len({item["id"] for workspace in payloads[0]["workspaces"] for item in workspace.get("datasets") or []})


def test_missing_property_is_not_empty_collection():
    flags = {
        "lineage": True,
        "datasource_details": True,
        "dataset_schema": True,
        "dataset_expressions": True,
        "artifact_users": True,
    }
    missing = assess_scan_payload({"workspaces": [{"id": "w1", "datasets": [{"id": "m1", "name": "Model"}]}]}, flags)
    empty = assess_scan_payload({"workspaces": [{"id": "w1", "datasets": [{"id": "m1", "name": "Model", "tables": []}]}]}, flags)
    assert missing["models"][0]["schema"] == "requested_but_missing_unknown"
    assert empty["models"][0]["schema"] == "requested_and_confirmed_empty"
