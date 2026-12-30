"""Report definition capability configuration."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from platform_intelligence.source_contracts import ContractError

MODES = {"initial", "incremental", "reconciliation", "targeted"}
FORMATS = {None, "PBIR", "PBIR-Legacy"}


def capabilities_path(project_root: Path) -> Path:
    return project_root / "config" / "report-definition-capabilities.json"


def load_report_definition_capabilities(project_root: Path, profile: dict | None = None, override: dict | None = None) -> dict:
    path = capabilities_path(project_root)
    if not path.is_file():
        raise ContractError("Missing config/report-definition-capabilities.json")
    document = json.loads(path.read_text(encoding="utf-8"))
    if document.get("config_version") != "report-definition-capabilities-1":
        raise ContractError("report definition config_version must be report-definition-capabilities-1")
    resolved = {
        "enabled": document.get("enabled"),
        "acquisition_mode": document.get("acquisition_mode"),
        "reconciliation_interval_days": document.get("reconciliation_interval_days"),
        "requested_format": document.get("requested_format"),
        "workspace_allowlist": list(document.get("workspace_allowlist") or []),
        "report_allowlist": list(document.get("report_allowlist") or []),
    }
    overlay = (profile or {}).get("report_definitions")
    if overlay is not None:
        if not isinstance(overlay, dict):
            raise ContractError("profile.report_definitions must be an object.")
        resolved.update(overlay)
    if override is not None:
        if not isinstance(override, dict):
            raise ContractError("report definition override must be an object.")
        resolved.update(override)
    _validate(resolved)
    fingerprint = hashlib.sha256(json.dumps(resolved, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    return {
        "config_version": document["config_version"],
        "capabilities": resolved,
        "fingerprint": fingerprint,
        "empty_allowlist_policy": "empty_means_discovered_inventory_only",
    }


def _validate(config: dict) -> None:
    if not isinstance(config.get("enabled"), bool):
        raise ContractError("report_definitions.enabled must be a boolean.")
    if config.get("acquisition_mode") not in MODES:
        raise ContractError("report_definitions.acquisition_mode is invalid.")
    days = config.get("reconciliation_interval_days")
    if not isinstance(days, int) or isinstance(days, bool) or days < 1:
        raise ContractError("report_definitions.reconciliation_interval_days must be a positive integer.")
    if config.get("requested_format") not in FORMATS:
        raise ContractError("report_definitions.requested_format must be null, PBIR, or PBIR-Legacy.")
    for key in ("workspace_allowlist", "report_allowlist"):
        value = config.get(key)
        if not isinstance(value, list) or any(not isinstance(item, str) or not item for item in value):
            raise ContractError(f"report_definitions.{key} must be an array of identifiers.")
