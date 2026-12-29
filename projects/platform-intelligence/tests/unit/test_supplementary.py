import hashlib
import json
from pathlib import Path

from platform_intelligence.checkpoints import CheckpointStore
from platform_intelligence.clock import RecordingSleeper
from platform_intelligence.runner import execute_source
from tests.conftest import CLOCK, PROJECT, project_config


def _source(config, source_id, file_path: Path | None = None):
    source = config.sources[source_id]
    if file_path is not None:
        source.raw = dict(source.raw)
        source.raw["file"] = str(file_path)
    return source


def _run(tmp_path: Path, source):
    return execute_source(project_config(), source, tmp_path, clock=CLOCK, sleeper=RecordingSleeper())


def test_valid_supplementary_file(tmp_path: Path):
    config = project_config()
    manifest = _run(tmp_path, config.sources["supplementary.ownership_registry"])
    assert manifest["extraction_status"] == "succeeded"
    assert manifest["completeness_status"] == "complete"
    assert manifest["source_classification"] == "supplementary_operational"
    original = (tmp_path / manifest["artifacts"][0]["path"]).read_bytes()
    expected = (PROJECT / "fixtures" / "smoke" / "supplementary" / "ownership_registry.json").read_bytes()
    assert original == expected
    assert hashlib.sha256(original).hexdigest() == manifest["artifacts"][0]["sha256"]


def test_missing_file_is_not_zero_activity(tmp_path: Path):
    config = project_config()
    source = _source(config, "supplementary.incidents", Path("fixtures/smoke/supplementary/does-not-exist.json"))
    manifest = _run(tmp_path, source)
    assert manifest["error_class"] == "missing_supplementary"
    assert manifest["record_count"] is None
    assert manifest["completeness_status"] == "incomplete"
    assert CheckpointStore(tmp_path).load(source.id).commits == []


def test_empty_valid_file(tmp_path: Path):
    config = project_config()
    path = tmp_path / "empty.json"
    path.write_text(
        json.dumps(
            {
                "source_id": "supplementary.incidents",
                "classification": "supplementary_operational",
                "contract": "original_demonstration",
                "records": [],
            }
        ),
        encoding="utf-8",
    )
    source = _source(config, "supplementary.incidents", path)
    manifest = _run(tmp_path / "runtime", source)
    assert manifest["extraction_status"] == "empty"
    assert manifest["completeness_status"] == "complete"
    assert manifest["record_count"] == 0


def test_invalid_schema_is_quarantined(tmp_path: Path):
    config = project_config()
    path = tmp_path / "bad.json"
    path.write_text(
        json.dumps({"source_id": "supplementary.incidents", "classification": "supplementary_operational", "records": [{"incident_id": ""}]}),
        encoding="utf-8",
    )
    source = _source(config, "supplementary.incidents", path)
    manifest = _run(tmp_path / "runtime", source)
    assert manifest["extraction_status"] == "failed"
    assert manifest["error_class"] == "quarantined"
    assert list((tmp_path / "runtime" / "bronze").rglob("quarantine.json"))


def test_partial_record_quarantine_does_not_commit(tmp_path: Path):
    config = project_config()
    path = tmp_path / "mixed.json"
    path.write_text(
        json.dumps(
            {
                "source_id": "supplementary.governance_exceptions",
                "classification": "configuration",
                "records": [
                    {
                        "approval_reference": "SMOKE-EX-001",
                        "approval_status": "approved",
                        "effective_from": "2026-04-01",
                        "exception_id": "SMOKE-EX-001",
                        "exception_type": "direct_user_limit",
                        "observed_at": "2026-04-01T00:00:00Z",
                        "policy_id": "smoke-policy-1",
                        "reason": "Smoke exception",
                        "workspace_id": "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
                    },
                    {"workspace_id": ""},
                ],
            }
        ),
        encoding="utf-8",
    )
    source = _source(config, "supplementary.governance_exceptions", path)
    manifest = _run(tmp_path / "runtime", source)
    assert manifest["extraction_status"] == "partial"
    assert manifest["completeness_status"] == "incomplete"
    assert CheckpointStore(tmp_path / "runtime").load(source.id).commits == []


def test_duplicate_intake_does_not_create_a_second_commit(tmp_path: Path):
    config = project_config()
    source = config.sources["supplementary.adoption_targets"]
    first = _run(tmp_path, source)
    second = _run(tmp_path, source)
    assert first["logical_commit"] == "committed"
    assert second["logical_commit"] == "duplicate"
    assert len(CheckpointStore(tmp_path).load(source.id).commits) == 1
    assert len(list((tmp_path / "bronze" / source.id).rglob("original.json"))) == 2


def test_financial_file_is_labeled_as_demonstration_contract(tmp_path: Path):
    config = project_config()
    manifest = _run(tmp_path, config.sources["supplementary.license_expenditure"])
    payload = json.loads((tmp_path / manifest["artifacts"][0]["path"]).read_text(encoding="utf-8"))
    assert payload["contract"] == "original_demonstration"
    assert payload["records"][0]["amount_demonstration_dollars"] == 100.0
    assert manifest["source_classification"] == "supplementary_financial"
