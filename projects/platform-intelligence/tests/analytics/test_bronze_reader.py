"""Bronze reader checks using a temporary manifest tree."""

import hashlib
import json
from pathlib import Path

from platform_intelligence.bronze_reader import discover_bronze, trusted_extracts


def _write_extract(root: Path, run_id: str, payload: dict, *, complete: str = "complete", commit: str = "committed", checksum: str | None = None) -> None:
    run_dir = root / "bronze" / "powerbi.activity_events" / "2026-04-02_2026-04-02" / run_id
    run_dir.mkdir(parents=True)
    payload_path = run_dir / "payload-0001.json"
    text = json.dumps(payload)
    payload_path.write_text(text, encoding="utf-8")
    digest = checksum or hashlib.sha256(payload_path.read_bytes()).hexdigest()
    manifest = {
        "source_id": "powerbi.activity_events",
        "period": "2026-04-02_2026-04-02",
        "run_id": run_id,
        "observation_start": "2026-04-02",
        "observation_end": "2026-04-02",
        "observation_at": "2026-04-02T23:59:59Z",
        "extracted_at": "2026-12-16T00:00:00Z",
        "completeness_status": complete,
        "extraction_status": "succeeded" if complete == "complete" else "failed",
        "logical_commit": commit,
        "source_coverage": "complete",
        "source_classification": "api",
        "artifacts": [{"path": str(payload_path.relative_to(root)).replace("\\", "/"), "sha256": digest}],
    }
    (run_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    log_dir = root / "logs"
    log_dir.mkdir(exist_ok=True)
    (log_dir / f"{run_id}.jsonl").write_text(
        json.dumps({"event": "request", "request": "/admin/activityevents?startDateTime=2026-04-02"}) + "\n",
        encoding="utf-8",
    )


def test_incomplete_and_bad_checksum_extracts_are_not_trusted(tmp_path: Path):
    _write_extract(tmp_path, "run-complete", {"activityEventEntities": []})
    _write_extract(tmp_path, "run-incomplete", {"activityEventEntities": []}, complete="incomplete", commit="not_committed")
    _write_extract(tmp_path, "run-bad", {"activityEventEntities": [{"Id": "x"}]}, checksum="0" * 64)
    extracts = discover_bronze(tmp_path)
    trusted = trusted_extracts(extracts)
    assert len(extracts) == 3
    assert [item.run_id for item in trusted] == ["run-complete"]
    assert any(not item.checksum_ok for item in extracts)
    assert any(item.completeness_status != "complete" for item in extracts)


def test_complete_empty_extract_is_trusted(tmp_path: Path):
    _write_extract(tmp_path, "run-empty", {"value": []})
    manifest_path = next(tmp_path.rglob("manifest.json"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["extraction_status"] = "empty"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    trusted = trusted_extracts(discover_bronze(tmp_path))
    assert [item.run_id for item in trusted] == ["run-empty"]


def test_duplicate_logical_commit_is_kept_when_the_request_differs(tmp_path: Path):
    _write_extract(tmp_path, "run-a", {"value": []}, commit="committed")
    _write_extract(tmp_path, "run-b", {"value": []}, commit="duplicate")
    log = tmp_path / "logs" / "run-b.jsonl"
    log.write_text(json.dumps({"event": "request", "request": "/admin/groups/bbbb/users"}) + "\n", encoding="utf-8")
    trusted = trusted_extracts(discover_bronze(tmp_path))
    assert {item.run_id for item in trusted} == {"run-a", "run-b"}
