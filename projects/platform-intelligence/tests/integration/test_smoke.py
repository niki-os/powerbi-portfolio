import json
from pathlib import Path

from platform_intelligence.cli import main
from platform_intelligence.runner import execute_many
from tests.conftest import CLOCK, PROJECT, project_config


def test_smoke_group_completes_without_credentials(tmp_path: Path):
    config = project_config()
    manifests = execute_many(
        config,
        config.groups["smoke"],
        tmp_path,
        scenario="success",
        window=None,
        clock=CLOCK,
    )
    assert len(manifests) == 27
    incomplete = [item["source_id"] for item in manifests if item["completeness_status"] != "complete"]
    assert incomplete == []
    by_id = {item["source_id"]: item for item in manifests}
    assert by_id["powerbi.activity_events"]["page_count"] == 3
    assert by_id["powerbi.workspace_scanner"]["extraction_status"] == "succeeded"
    assert by_id["supplementary.ownership_registry"]["record_count"] == 1
    assert by_id["fabric.admin_workspaces"]["page_count"] == 2
    combined = json.dumps(manifests)
    assert "Niki2" not in combined
    assert "client_secret" not in combined


def test_cli_lists_sources_and_validates():
    assert main(["--project", str(PROJECT), "validate-config"]) == 0
    assert main(["--project", str(PROJECT), "sources"]) == 0


def test_cli_smoke_source_and_failed_scenario(tmp_path: Path, capsys):
    code = main(
        [
            "--project",
            str(PROJECT),
            "--runtime",
            str(tmp_path),
            "run",
            "--source",
            "powerbi.activity_events",
            "--window",
            "2026-04-02:2026-04-03",
        ]
    )
    assert code == 0
    captured = capsys.readouterr()
    assert "powerbi.activity_events" in captured.out
    assert "completeness=complete" in captured.out
    failed = main(
        [
            "--project",
            str(PROJECT),
            "--runtime",
            str(tmp_path / "failed"),
            "run",
            "--source",
            "powerbi.capacities",
            "--scenario",
            "permanent_failure",
        ]
    )
    assert failed == 1


def test_cli_rejects_unknown_source():
    assert main(["--project", str(PROJECT), "run", "--source", "missing.source"]) == 2
