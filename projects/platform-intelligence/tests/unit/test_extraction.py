import hashlib
import json
from datetime import date
from pathlib import Path

from platform_intelligence.checkpoints import CheckpointStore
from platform_intelligence.clock import RecordingSleeper
from platform_intelligence.runner import execute_source
from tests.conftest import CLOCK, project_config

WINDOW = (date(2026, 4, 2), date(2026, 4, 3))


def _run(tmp_path: Path, source_id: str, scenario: str = "success", window=WINDOW):
    config = project_config()
    if scenario == "scan_timeout":
        config.max_polls = 2
    return execute_source(
        config,
        config.sources[source_id],
        tmp_path,
        scenario=scenario,
        window=window,
        clock=CLOCK,
        sleeper=RecordingSleeper(),
    )


def _payloads(tmp_path: Path, manifest: dict) -> list[dict]:
    found = []
    for artifact in manifest["artifacts"]:
        body = (tmp_path / artifact["path"]).read_bytes()
        digest = hashlib.sha256(body).hexdigest()
        assert digest == artifact["sha256"]
        assert "Niki2" not in artifact["path"]
        assert not Path(artifact["path"]).is_absolute()
        found.append(json.loads(body))
    return found


def test_single_page_capacity_snapshot(tmp_path: Path):
    manifest = _run(tmp_path, "powerbi.capacities")
    payloads = _payloads(tmp_path, manifest)
    assert manifest["completeness_status"] == "complete"
    assert manifest["page_count"] == 1
    assert payloads[0]["value"][0]["id"] == "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"
    assert payloads[0]["value"][0]["sku"] == "F2"


def test_multi_page_fabric_workspaces(tmp_path: Path):
    manifest = _run(tmp_path, "fabric.admin_workspaces")
    payloads = _payloads(tmp_path, manifest)
    names = [page["workspaces"][0]["name"] for page in payloads]
    assert manifest["page_count"] == 2
    assert manifest["record_count"] == 2
    assert names == ["Kinfield | Platform | Smoke", "Kinfield | Finance | Smoke"]
    assert payloads[1]["continuationToken"] is None


def test_odata_next_link_users(tmp_path: Path):
    manifest = _run(tmp_path, "graph.users")
    payloads = _payloads(tmp_path, manifest)
    ids = [page["value"][0]["id"] for page in payloads]
    assert ids == ["55555555-5555-5555-5555-555555555555", "66666666-6666-6666-6666-666666666666"]
    assert "@odata.nextLink" not in payloads[1]


def test_empty_activity_extraction_is_successful_and_not_a_failure(tmp_path: Path):
    manifest = _run(tmp_path, "powerbi.activity_events", "empty")
    assert manifest["extraction_status"] == "empty"
    assert manifest["completeness_status"] == "complete"
    assert manifest["record_count"] == 0
    assert manifest["error_class"] == "none"
    store = CheckpointStore(tmp_path)
    assert store.load("powerbi.activity_events").committed_watermark == "2026-04-03"


def test_repeated_continuation_is_partial(tmp_path: Path):
    manifest = _run(tmp_path, "powerbi.activity_events", "repeated_token")
    assert manifest["extraction_status"] == "partial"
    assert manifest["error_class"] == "repeated_continuation"
    assert manifest["completeness_status"] == "incomplete"
    assert CheckpointStore(tmp_path).load("powerbi.activity_events").committed_watermark is None


def test_malformed_response_is_not_an_empty_success(tmp_path: Path):
    manifest = _run(tmp_path, "powerbi.capacities", "malformed")
    assert manifest["error_class"] == "invalid_response"
    assert manifest["extraction_status"] == "failed"
    assert manifest["completeness_status"] == "incomplete"


def test_partial_page_does_not_advance_watermark(tmp_path: Path):
    manifest = _run(tmp_path, "powerbi.activity_events", "partial_page")
    assert manifest["extraction_status"] == "partial"
    assert manifest["error_class"] == "retry_exhausted"
    assert CheckpointStore(tmp_path).load("powerbi.activity_events").committed_watermark is None
    assert any(path.name.startswith("payload-") for path in tmp_path.rglob("payload-*.json"))


def test_successful_scanner_workflow(tmp_path: Path):
    manifest = _run(tmp_path, "powerbi.workspace_scanner")
    payloads = _payloads(tmp_path, manifest)
    assert manifest["completeness_status"] == "complete"
    statuses = [item.get("status") for item in payloads if isinstance(item, dict) and "status" in item]
    assert "Succeeded" in statuses
    reports = payloads[-1]["workspaces"][0]["reports"]
    assert reports[0]["id"] == "22222222-2222-2222-2222-222222222222"
    assert reports[0]["endorsementDetails"]["endorsement"] == "Certified"


def test_failed_scanner_does_not_commit(tmp_path: Path):
    manifest = _run(tmp_path, "powerbi.workspace_scanner", "scan_failed")
    assert manifest["extraction_status"] == "failed"
    assert "Failed" in manifest["error_detail"]
    assert manifest["completeness_status"] == "incomplete"
    assert CheckpointStore(tmp_path).load("powerbi.workspace_scanner").commits == []


def test_scanner_polling_timeout(tmp_path: Path):
    manifest = _run(tmp_path, "powerbi.workspace_scanner", "scan_timeout")
    assert manifest["error_class"] == "async_timeout"
    assert manifest["completeness_status"] == "incomplete"
    assert RecordingSleeper().delays == []


def test_scanner_result_retrieval_failure(tmp_path: Path):
    manifest = _run(tmp_path, "powerbi.workspace_scanner", "scan_result_failure")
    assert manifest["extraction_status"] == "partial"
    assert manifest["error_class"] == "retry_exhausted"
    assert CheckpointStore(tmp_path).load("powerbi.workspace_scanner").commits == []


def test_incremental_watermark_overlap_and_idempotency(tmp_path: Path):
    first = _run(tmp_path, "powerbi.activity_events")
    ids = []
    for payload in _payloads(tmp_path, first):
        ids.extend(entity["Id"] for entity in payload["activityEventEntities"])
    assert ids == ["evt-0402-a", "evt-0402-b", "evt-0403-a"]
    assert first["logical_commit"] == "committed"
    assert first["committed_watermark"] == "2026-04-03"
    assert first["previous_watermark"] is None
    second = _run(tmp_path, "powerbi.activity_events")
    assert second["logical_commit"] == "duplicate"
    assert second["completeness_status"] == "complete"
    assert len(CheckpointStore(tmp_path).load("powerbi.activity_events").commits) == 1
    rerun_window = (date(2026, 4, 3), date(2026, 4, 3))
    third = _run(tmp_path, "powerbi.activity_events", window=rerun_window)
    third_ids = []
    for payload in _payloads(tmp_path, third):
        third_ids.extend(entity["Id"] for entity in payload["activityEventEntities"])
    assert third_ids == ["evt-0403-a"]
    assert third["logical_commit"] == "committed"
    assert third["committed_watermark"] == "2026-04-03"
    late = _run(tmp_path, "powerbi.activity_events", "late_arrival")
    late_ids = []
    for payload in _payloads(tmp_path, late):
        late_ids.extend(entity["Id"] for entity in payload["activityEventEntities"])
    assert "evt-0403-late" in late_ids
    assert late["logical_commit"] == "committed"
    assert late["snapshot_id"] != first["snapshot_id"]
    assert CheckpointStore(tmp_path).load("powerbi.activity_events").committed_watermark == "2026-04-03"
    assert len(list((tmp_path / "bronze" / "powerbi.activity_events").rglob("manifest.json"))) == 4


def test_throttled_extraction_recovers(tmp_path: Path):
    manifest = _run(tmp_path, "powerbi.capacities", "throttle_then_success")
    assert manifest["completeness_status"] == "complete"
    assert manifest["throttle_count"] == 1
    assert manifest["retry_count"] == 1


def test_permanent_request_failure(tmp_path: Path):
    manifest = _run(tmp_path, "powerbi.capacities", "permanent_failure")
    assert manifest["error_class"] == "permanent_failure"
    assert manifest["retry_count"] == 0
    assert CheckpointStore(tmp_path).load("powerbi.capacities").commits == []


def test_duplicate_activity_records_are_preserved_raw(tmp_path: Path):
    manifest = _run(tmp_path, "powerbi.activity_events", "duplicate_records")
    ids = []
    for payload in _payloads(tmp_path, manifest):
        ids.extend(entity["Id"] for entity in payload["activityEventEntities"])
    assert ids.count("evt-0402-a") == 2


def test_failed_then_successful_rerun_keeps_both_attempts(tmp_path: Path):
    failed = _run(tmp_path, "powerbi.refresh_history", "permanent_failure")
    recovered = _run(tmp_path, "powerbi.refresh_history")
    assert failed["completeness_status"] == "incomplete"
    assert recovered["logical_commit"] == "committed"
    assert recovered["record_count"] == 1
    manifests = list((tmp_path / "bronze" / "powerbi.refresh_history").rglob("manifest.json"))
    assert len(manifests) == 2
    text = json.dumps(json.loads((tmp_path / recovered["manifest_path"]).read_text(encoding="utf-8")))
    assert "Niki2" not in text
    assert recovered["origin"] == "simulator"


def test_manifest_records_simulated_origin(tmp_path: Path):
    manifest = _run(tmp_path, "powerbi.gateways")
    assert manifest["simulated"] is True
    assert manifest["source_classification"] == "api_shaped_fixture"
    log_files = list((tmp_path / "logs").glob("*.jsonl"))
    lines = log_files[0].read_text(encoding="utf-8").splitlines()
    first = json.loads(lines[0])
    assert first["origin"] == "simulator"
    assert "not a live Microsoft tenant observation" in first["note"]
