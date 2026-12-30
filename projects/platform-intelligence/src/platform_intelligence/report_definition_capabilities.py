"""Report definition capability configuration."""

from __future__ import annotations

from pathlib import Path

from platform_intelligence.definition_capabilities import load_definition_capabilities

FORMATS = {None, "PBIR", "PBIR-Legacy"}


def load_report_definition_capabilities(project_root: Path, profile: dict | None = None, override: dict | None = None) -> dict:
    return load_definition_capabilities(
        project_root,
        filename="report-definition-capabilities.json",
        config_version="report-definition-capabilities-1",
        capability_name="report_definitions",
        allowlist_keys=("report_allowlist",),
        formats=FORMATS,
        profile=profile,
        override=override,
        profile_key="report_definitions",
    )
