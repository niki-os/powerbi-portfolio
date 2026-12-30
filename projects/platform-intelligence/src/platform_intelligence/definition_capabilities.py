"""Shared definition capability configuration."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from platform_intelligence.source_contracts import ContractError

MODES = {"initial", "incremental", "reconciliation", "targeted"}


def load_definition_capabilities(
    project_root: Path,
    *,
    filename: str,
    config_version: str,
    capability_name: str,
    allowlist_keys: tuple[str, ...],
    formats: set,
    profile: dict | None = None,
    override: dict | None = None,
    profile_key: str,
) -> dict:
    path = project_root / "config" / filename
    if not path.is_file():
        raise ContractError(f"Missing config/{filename}")
    document = json.loads(path.read_text(encoding="utf-8"))
    if document.get("config_version") != config_version:
        raise ContractError(f"{capability_name} config_version must be {config_version}")
    resolved = {
        "enabled": document.get("enabled"),
        "acquisition_mode": document.get("acquisition_mode"),
        "reconciliation_interval_days": document.get("reconciliation_interval_days"),
        "requested_format": document.get("requested_format"),
        "workspace_allowlist": list(document.get("workspace_allowlist") or []),
    }
    for key in allowlist_keys:
        resolved[key] = list(document.get(key) or [])
    overlay = (profile or {}).get(profile_key)
    if overlay is not None:
        if not isinstance(overlay, dict):
            raise ContractError(f"profile.{profile_key} must be an object.")
        resolved.update(overlay)
    if override is not None:
        if not isinstance(override, dict):
            raise ContractError(f"{capability_name} override must be an object.")
        resolved.update(override)
    _validate(resolved, capability_name, allowlist_keys, formats)
    fingerprint = hashlib.sha256(json.dumps(resolved, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    return {
        "config_version": document["config_version"],
        "capabilities": resolved,
        "fingerprint": fingerprint,
        "empty_allowlist_policy": "empty_means_discovered_inventory_only",
    }


def _validate(config: dict, capability_name: str, allowlist_keys: tuple[str, ...], formats: set) -> None:
    if not isinstance(config.get("enabled"), bool):
        raise ContractError(f"{capability_name}.enabled must be a boolean.")
    if config.get("acquisition_mode") not in MODES:
        raise ContractError(f"{capability_name}.acquisition_mode is invalid.")
    days = config.get("reconciliation_interval_days")
    if not isinstance(days, int) or isinstance(days, bool) or days < 1:
        raise ContractError(f"{capability_name}.reconciliation_interval_days must be a positive integer.")
    if config.get("requested_format") not in formats:
        raise ContractError(f"{capability_name}.requested_format is invalid.")
    for key in ("workspace_allowlist", *allowlist_keys):
        value = config.get(key)
        if not isinstance(value, list) or any(not isinstance(item, str) or not item for item in value):
            raise ContractError(f"{capability_name}.{key} must be an array of identifiers.")
