"""Shared paths for the platform intelligence tests."""

from datetime import datetime, timezone
from pathlib import Path

from platform_intelligence.clock import FixedClock
from platform_intelligence.config import load_project

PROJECT = Path(__file__).resolve().parents[1]
CLOCK = FixedClock(datetime(2026, 4, 3, 12, 0, tzinfo=timezone.utc))


def project_config():
    return load_project(PROJECT)
