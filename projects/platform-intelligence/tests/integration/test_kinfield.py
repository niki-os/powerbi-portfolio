import hashlib
import json
from datetime import date
from pathlib import Path

from platform_intelligence.checkpoints import CheckpointStore
from platform_intelligence.clock import FixedClock, RecordingSleeper
from platform_intelligence.config import load_project
from platform_intelligence.kinfield_transport import KinfieldTransport
from platform_intelligence.replay import replay_kinfield
from platform_intelligence.runner import execute_source
from generation.generate_evidence import generate
from tests.conftest import CLOCK, PROJECT


def _hashes(root: Path) -> dict[str, str]:
    found = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            found[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return found


def test_generation_is_byte_identical(tmp_path: Path):
    first = tmp_path / "one"
    second = tmp_path / "two"
    generate(PROJECT, first)
    generate(PROJECT, second)
    assert _hashes(first) == _hashes(second)
    coverage = json.loads((first / "coverage.json").read_text(encoding="utf-8"))
    manifest = json.loads((first / "generation-manifest.json").read_text(encoding="utf-8"))
    assert manifest["generator_version"] == "kinfield-evidence-2"
    assert manifest["previous_generator_version"] == "kinfield-evidence-1"
    assert coverage["activity_events"] + coverage["recovered_activity_events"] == 20000
    assert coverage["recovered_activity_events"] > 0
    assert (first / "recovery" / "api" / "activity" / "2026-08-15.json").is_file()
    assert len(coverage["workspaces"]) == 24
    assert len(coverage["models"]) == 28
    assert "2026-08-15" in coverage["activity_gap_dates"]
    assert not (first / "api" / "activity" / "2026-08-15.json").exists()


def test_historical_fixture_selection_changes_with_observation_date():
    transport = KinfieldTransport(PROJECT / "fixtures" / "kinfield", "success", "2026-06-30T23:59:59Z")
    from platform_intelligence.models import ApiRequest

    index = json.loads((PROJECT / "fixtures" / "kinfield" / "scenario-index.json").read_text(encoding="utf-8"))
    workspace = index["entities"]["ws-platform-prod"]
    guest = index["entities"]["idris"]
    url = f"https://api.powerbi.com/v1.0/myorg/admin/groups/{workspace}/users"
    june = transport.send(ApiRequest("GET", url, (), None, "powerbi.workspace_access")).json_body()
    transport.observation_at = "2026-07-31T23:59:59Z"
    july = transport.send(ApiRequest("GET", url, (), None, "powerbi.workspace_access")).json_body()
    june_admins = {row["identifier"] for row in june["value"] if row["groupUserAccessRight"] == "Admin"}
    july_admins = {row["identifier"] for row in july["value"] if row["groupUserAccessRight"] == "Admin"}
    assert guest not in june_admins
    assert guest in july_admins


def test_replay_keeps_observation_and_extraction_apart(tmp_path: Path):
    summary = replay_kinfield(
        load_project(PROJECT),
        tmp_path,
        PROJECT / "fixtures" / "kinfield",
        snapshot_limit=1,
        activity_windows=[(date(2026, 4, 1), date(2026, 4, 1))],
    )
    assert summary["incomplete"] == []
    assert summary["extracted_at"].startswith("2026-12-16")
    manifests = list(tmp_path.rglob("manifest.json"))
    sample = json.loads(manifests[0].read_text(encoding="utf-8"))
    assert sample["extracted_at"].startswith("2026-12-16")
    assert sample["observation_at"].startswith("2026-")
    assert sample["observation_at"][:10] != sample["extracted_at"][:10]
    supplementary = next(path for path in manifests if "supplementary.ownership_registry" in path.as_posix())
    body = json.loads(supplementary.read_text(encoding="utf-8"))
    assert body["source_file_bytes"] > 0
    assert body["artifacts"][0]["byte_size"] == body["source_file_bytes"]
    original = (tmp_path / body["artifacts"][0]["path"]).read_bytes()
    assert hashlib.sha256(original).hexdigest() == body["artifacts"][0]["sha256"]


def test_identical_replay_window_is_a_logical_duplicate(tmp_path: Path):
    config = load_project(PROJECT)
    window = (date(2026, 4, 2), date(2026, 4, 2))
    clock = FixedClock(__import__("datetime").datetime(2026, 12, 16, tzinfo=__import__("datetime").timezone.utc))
    first = execute_source(
        config,
        config.sources["powerbi.activity_events"],
        tmp_path,
        profile="kinfield",
        fixture_dir=PROJECT / "fixtures" / "kinfield",
        window=window,
        observation_at="2026-04-02T23:59:59Z",
        clock=clock,
        sleeper=RecordingSleeper(),
    )
    second = execute_source(
        config,
        config.sources["powerbi.activity_events"],
        tmp_path,
        profile="kinfield",
        fixture_dir=PROJECT / "fixtures" / "kinfield",
        window=window,
        observation_at="2026-04-02T23:59:59Z",
        clock=clock,
        sleeper=RecordingSleeper(),
    )
    assert first["logical_commit"] == "committed"
    assert second["logical_commit"] == "duplicate"
    assert len(CheckpointStore(tmp_path).load("powerbi.activity_events").commits) == 1
    assert len(list((tmp_path / "bronze" / "powerbi.activity_events").rglob("manifest.json"))) == 2


def test_validation_fixtures_are_outside_canonical_history():
    kinfield_text = "\n".join(path.read_text(encoding="utf-8") for path in (PROJECT / "fixtures" / "kinfield" / "supplementary").glob("*.json"))
    assert "MysteryBadge" not in kinfield_text
    assert "evt-validation-blank-user" not in kinfield_text
    invalid = json.loads((PROJECT / "fixtures" / "validation" / "capacity-invalid-operations.json").read_text(encoding="utf-8"))
    row = invalid["records"][0]
    assert row["normal_operations"] + row["delayed_operations"] + row["rejected_operations"] != row["eligible_operations"]


def test_full_history_replay(tmp_path: Path):
    summary = replay_kinfield(load_project(PROJECT), tmp_path, PROJECT / "fixtures" / "kinfield")
    assert summary["incomplete"] == []
    assert summary["snapshot_dates"][0] == "2026-04-06"
    assert "2026-12-15" in summary["snapshot_dates"]
    assert ["2026-08-01", "2026-08-14"] in summary["activity_windows"]
    assert ["2026-08-16", "2026-08-31"] in summary["activity_windows"]
    assert any(gap["date"] == "2026-08-15" for gap in summary["evidence_gaps"])
