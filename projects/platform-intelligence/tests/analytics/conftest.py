"""Shared canonical Bronze fixture for analytical tests."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from platform_intelligence.analytics.pipeline import build_analytics


def bronze_runtime() -> Path:
    configured = os.environ.get("KINFIELD_BRONZE")
    if configured:
        return Path(configured)
    return Path(os.environ.get("TEMP") or os.environ.get("TMP") or "/tmp") / "kinfield-bronze-v2"


@pytest.fixture(scope="session")
def analytics_output(tmp_path_factory):
    bronze = bronze_runtime()
    if not (bronze / "bronze").is_dir():
        pytest.skip("Canonical Bronze runtime is not present.")
    output = tmp_path_factory.mktemp("kinfield-analytics")
    project = Path(__file__).resolve().parents[2]
    build_analytics(project, bronze, output)
    return output
