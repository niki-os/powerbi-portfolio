"""Semantic model definition capability configuration."""

from __future__ import annotations

from pathlib import Path

from platform_intelligence.definition_capabilities import load_definition_capabilities

FORMATS = {None, "TMDL", "TMSL"}


def load_semantic_model_definition_capabilities(project_root: Path, profile: dict | None = None, override: dict | None = None) -> dict:
    return load_definition_capabilities(
        project_root,
        filename="semantic-model-definition-capabilities.json",
        config_version="semantic-model-definition-capabilities-1",
        capability_name="semantic_model_definitions",
        allowlist_keys=("semantic_model_allowlist",),
        formats=FORMATS,
        profile=profile,
        override=override,
        profile_key="semantic_model_definitions",
    )
