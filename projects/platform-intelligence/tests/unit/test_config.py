import json
from pathlib import Path

import pytest

from platform_intelligence.config import ConfigError, load_project
from tests.conftest import project_config


def test_valid_configuration_loads_the_smoke_catalog():
    config = project_config()
    assert config.config_version == "ingestion-1"
    assert len(config.sources) == 27
    assert "powerbi.activity_events" in config.groups["smoke"]
    assert config.sources["powerbi.activity_events"].raw["pagination"] == "activity_continuation"


def test_missing_configuration_file(tmp_path: Path):
    with pytest.raises(ConfigError, match="Missing configuration file"):
        load_project(tmp_path)


def test_invalid_source_definition(tmp_path: Path):
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    (config_dir / "ingestion.json").write_text(
        json.dumps(
            {
                "config_version": "ingestion-1",
                "retry": {"max_attempts": 1, "base_delay_seconds": 0, "max_delay_seconds": 1},
                "smoke_window": {"start": "2026-04-02", "end": "2026-04-03"},
            }
        ),
        encoding="utf-8",
    )
    (config_dir / "sources.json").write_text(
        json.dumps({"sources": [{"id": "broken", "family": "powerbi", "classification": "api_shaped_fixture", "strategy": "snapshot_paginated"}]}),
        encoding="utf-8",
    )
    with pytest.raises(ConfigError, match="missing method"):
        load_project(tmp_path)


def test_duplicate_source_identifiers(tmp_path: Path):
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    (config_dir / "ingestion.json").write_text(
        json.dumps(
            {
                "retry": {"max_attempts": 1, "base_delay_seconds": 0, "max_delay_seconds": 1},
                "smoke_window": {"start": "2026-04-02", "end": "2026-04-03"},
            }
        ),
        encoding="utf-8",
    )
    entry = {
        "id": "same",
        "family": "powerbi",
        "classification": "api_shaped_fixture",
        "strategy": "snapshot_paginated",
        "method": "GET",
        "service": "https://api.powerbi.com",
        "path": "/v1.0/myorg/admin/capacities",
        "pagination": "none",
    }
    (config_dir / "sources.json").write_text(json.dumps({"sources": [entry, dict(entry)]}), encoding="utf-8")
    with pytest.raises(ConfigError, match="Duplicate source identifier"):
        load_project(tmp_path)
